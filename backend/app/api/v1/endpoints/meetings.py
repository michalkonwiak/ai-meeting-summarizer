import logging
import os
import shutil
from pathlib import Path
from typing import Annotated, Any
from uuid import uuid4

import aiofiles
from fastapi import (
    APIRouter,
    BackgroundTasks,
    File,
    HTTPException,
    UploadFile,
    status,
)

from app.core.config import settings
from app.models.schemas import (
    ErrorResponse,
    HealthResponse,
    ProcessingStage,
    TaskResultResponse,
    TaskStatus,
    TaskStatusResponse,
    UploadResponse,
)
from app.services.llm_summarizer import llm_summarizer
from app.services.speaker_diarizer import speaker_diarizer
from app.services.task_manager import task_manager
from app.services.whisper_transcriber import whisper_transcriber

logger = logging.getLogger(__name__)

router = APIRouter()

TEMP_DIR = Path(settings.temp_upload_dir)
TEMP_DIR.mkdir(parents=True, exist_ok=True)

if not os.access(TEMP_DIR, os.W_OK):
    logger.warning("Temp directory %s is not writable. Attempting to recreate...", TEMP_DIR)
    shutil.rmtree(TEMP_DIR, ignore_errors=True)
    TEMP_DIR.mkdir(parents=True, exist_ok=True)

if not os.access(TEMP_DIR, os.W_OK):
    raise RuntimeError(
        f"Temp upload directory is not writable: {TEMP_DIR.resolve()}. "
        "Fix permissions or set TEMP_UPLOAD_DIR to a writable path."
    )




def validate_audio_file(file: UploadFile) -> None:
    if not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No file provided",
        )

    file_ext = Path(file.filename).suffix.lower()
    allowed_formats = settings.allowed_audio_formats_list

    if file_ext not in allowed_formats:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid file format. Allowed formats: {', '.join(allowed_formats)}",
        )

    logger.info("File validated: %s (%s)", file.filename, file_ext)


async def save_upload_file(upload_file: UploadFile, destination: Path) -> None:
    max_size = settings.max_upload_size
    bytes_read = 0

    try:
        async with aiofiles.open(destination, "wb") as out_file:
            while content := await upload_file.read(1024 * 1024):
                bytes_read += len(content)
                if bytes_read > max_size:
                    await out_file.close()
                    destination.unlink(missing_ok=True)
                    raise HTTPException(
                        status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                        detail=f"File too large. Maximum size: {max_size / (1024**2):.0f} MB",
                    )
                await out_file.write(content)

        logger.info("File saved: %s (%.2f MB)", destination, bytes_read / (1024**2))

    except HTTPException:
        raise
    except Exception as exc:
        logger.error("Failed to save file: %s", exc)
        destination.unlink(missing_ok=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to save uploaded file",
        ) from exc



async def process_meeting_audio(task_id: str, file_path: Path) -> None:
    wav_path: Path | None = None

    try:
        logger.info("Starting processing for task %s", task_id)

        await task_manager.update_task_status(
            task_id=task_id,
            status=TaskStatus.PROCESSING,
            stage=ProcessingStage.CONVERTING_AUDIO,
            progress=5,
            message="Converting audio to compatible format...",
        )

        wav_path = whisper_transcriber.convert_to_mono_wav(file_path)

        if file_path != wav_path and file_path.exists():
            file_path.unlink()
            logger.info("Deleted original file: %s", file_path)

        await task_manager.update_task_status(
            task_id=task_id,
            status=TaskStatus.TRANSCRIBING,
            stage=ProcessingStage.LOADING_MODEL,
            progress=10,
            message="Loading transcription model...",
        )

        await task_manager.update_task_status(
            task_id=task_id,
            status=TaskStatus.TRANSCRIBING,
            stage=ProcessingStage.TRANSCRIBING,
            progress=20,
            message="Transcribing audio (this may take a few minutes)...",
        )

        transcription = whisper_transcriber.transcribe(wav_path)

        await task_manager.update_task_status(
            task_id=task_id,
            status=TaskStatus.TRANSCRIBING,
            stage=ProcessingStage.TRANSCRIBING,
            progress=65,
            message="Transcription complete",
        )


        whisper_transcriber.unload_model()

        await task_manager.update_task_status(
            task_id=task_id,
            status=TaskStatus.PROCESSING,
            stage=ProcessingStage.DIARIZING,
            progress=68,
            message="Identifying speakers...",
        )

        transcription = speaker_diarizer.diarize(wav_path, transcription)

        speaker_diarizer.unload_model()

        await task_manager.update_task_status(
            task_id=task_id,
            status=TaskStatus.ANALYZING,
            stage=ProcessingStage.GENERATE_SUMMARY,
            progress=72,
            message="Generating AI summary and action items...",
        )

        summary = await llm_summarizer.generate_summary(transcription)

        await task_manager.update_task_status(
            task_id=task_id,
            status=TaskStatus.ANALYZING,
            stage=ProcessingStage.GENERATE_SUMMARY,
            progress=90,
            message="Summary generated, finalizing...",
        )

        await task_manager.store_result(
            task_id=task_id,
            transcription=transcription,
            summary=summary,
        )

        await task_manager.update_task_status(
            task_id=task_id,
            status=TaskStatus.COMPLETED,
            stage=ProcessingStage.CLEANUP,
            progress=95,
            message="Cleaning up temporary files...",
        )

        for path in [wav_path, file_path]:
            if path and path.exists():
                path.unlink()
                logger.info("Deleted temp file: %s", path)

        logger.info("Task %s completed successfully", task_id)

    except Exception as exc:
        logger.error("Task %s failed: %s", task_id, exc, exc_info=True)

        await task_manager.update_task_status(
            task_id=task_id,
            status=TaskStatus.FAILED,
            progress=0,
            message="Processing failed",
            error=str(exc),
        )

        for path in [file_path, wav_path]:
            if path and path.exists():
                path.unlink(missing_ok=True)
                logger.info("Cleaned up file after failure: %s", path)



@router.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    return HealthResponse()


@router.post(
    "/upload",
    response_model=UploadResponse,
    status_code=status.HTTP_202_ACCEPTED,
    responses={
        400: {"model": ErrorResponse},
        413: {"model": ErrorResponse},
        500: {"model": ErrorResponse},
    },
)
async def upload_meeting(
    background_tasks: BackgroundTasks,
    file: Annotated[UploadFile, File(description="Audio file of the meeting")],
) -> UploadResponse:
    try:
        validate_audio_file(file)

        await task_manager.connect()

        file_id = str(uuid4())
        file_ext = Path(file.filename or "audio.mp3").suffix
        temp_file_path = TEMP_DIR / f"{file_id}{file_ext}"

        await save_upload_file(file, temp_file_path)

        task_id = await task_manager.create_task(
            filename=file.filename or "unknown",
        )

        background_tasks.add_task(
            process_meeting_audio,
            task_id=task_id,
            file_path=temp_file_path,
        )

        logger.info("Upload accepted, task created: %s", task_id)

        return UploadResponse(
            task_id=task_id,
            status=TaskStatus.PENDING,
            message="File uploaded successfully. Processing started.",
        )

    except HTTPException:
        raise
    except Exception as exc:
        logger.error("Upload failed: %s", exc, exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to process upload",
        ) from exc


@router.get(
    "/status/{task_id}",
    response_model=TaskStatusResponse,
    responses={
        404: {"model": ErrorResponse},
        500: {"model": ErrorResponse},
    },
)
async def get_task_status(task_id: str) -> TaskStatusResponse:
    try:
        await task_manager.connect()

        task_data = await task_manager.get_task(task_id)

        if not task_data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Task not found: {task_id}",
            )

        return TaskStatusResponse(
            task_id=task_data["task_id"],
            status=TaskStatus(task_data["status"]),
            stage=ProcessingStage(task_data["stage"]) if task_data.get("stage") else None,
            progress=task_data.get("progress", 0),
            message=task_data.get("message"),
            error=task_data.get("error"),
            created_at=task_data["created_at"],
            updated_at=task_data["updated_at"],
        )

    except HTTPException:
        raise
    except Exception as exc:
        logger.error("Failed to get task status: %s", exc, exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve task status",
        ) from exc


@router.get(
    "/result/{task_id}",
    response_model=TaskResultResponse,
    responses={
        404: {"model": ErrorResponse},
        400: {"model": ErrorResponse},
        500: {"model": ErrorResponse},
    },
)
async def get_task_result(task_id: str) -> dict[str, Any]:
    try:
        await task_manager.connect()

        task_data = await task_manager.get_task(task_id)
        if not task_data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Task not found: {task_id}",
            )

        task_status = TaskStatus(task_data["status"])
        if task_status != TaskStatus.COMPLETED:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Task not completed yet. Current status: {task_status.value}",
            )

        result_data = await task_manager.get_result(task_id)
        if not result_data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Result not found for completed task",
            )

        result_data["status"] = task_data["status"]
        result_data["created_at"] = task_data["created_at"]

        return result_data

    except HTTPException:
        raise
    except Exception as exc:
        logger.error("Failed to get task result: %s", exc, exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve task result",
        ) from exc
