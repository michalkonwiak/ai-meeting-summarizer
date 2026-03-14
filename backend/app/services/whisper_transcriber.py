import gc
import logging
import subprocess
from pathlib import Path
from typing import TYPE_CHECKING

from faster_whisper import WhisperModel

from app.core.config import settings
from app.models.schemas import Transcription, TranscriptionSegment

if TYPE_CHECKING:
    from faster_whisper.transcribe import Segment

logger = logging.getLogger(__name__)

_INITIAL_PROMPTS: dict[str, str] = {
    "pl": (
        "Witam wszystkich na dzisiejszym spotkaniu. Na agendzie mamy omówienie "
        "postępów projekt oraz planowanie zadań"
        "na kolejny sprint. Proszę o zgłaszanie uwag i pytań w trakcie dyskusji. "
        "Będziemy mówić o architekturze systemu, integracji API, testach "
        "wydajnościowych i wdrożeniu na produkcję. Deadline na dostarczenie MVP "
        "to koniec tego miesiąca."
    ),
    "en": (
        "Welcome everyone to today's meeting. On the agenda we have project "
        "progress review, and sprint planning. "
        "We'll discuss system architecture, API integration, performance testing, "
        "and production deployment. The deadline for MVP delivery is end of month."
    ),
}


class WhisperTranscriber:
    def __init__(self) -> None:
        self._model: WhisperModel | None = None
        self._model_name = settings.whisper_model
        self._language = settings.whisper_language
        self._device = settings.whisper_device if settings.whisper_device != "auto" else "auto"
        self._compute_type = settings.whisper_compute_type
        self._beam_size = settings.whisper_beam_size

        logger.info(
            "WhisperTranscriber configured: model=%s, language=%s, device=%s, "
            "compute_type=%s, beam_size=%d",
            self._model_name,
            self._language,
            self._device,
            self._compute_type,
            self._beam_size,
        )

    def _ensure_model_loaded(self) -> WhisperModel:
        if self._model is None:
            logger.info(
                "Loading faster-whisper model '%s' (device=%s, compute_type=%s)...",
                self._model_name,
                self._device,
                self._compute_type,
            )
            self._model = WhisperModel(
                self._model_name,
                device=self._device,
                compute_type=self._compute_type,
            )
            logger.info("faster-whisper model loaded successfully")
        return self._model

    def unload_model(self) -> None:
        if self._model is None:
            return

        logger.info("Unloading faster-whisper model to free VRAM...")
        del self._model
        self._model = None
        gc.collect()

        # CTranslate2 manages its own CUDA memory; gc.collect() ensures
        # Python-side references are released promptly.
        logger.info("faster-whisper model unloaded")

    @staticmethod
    def convert_to_mono_wav(input_path: Path) -> Path:
        output_path = input_path.with_suffix(".converted.wav")

        try:
            result = subprocess.run(
                [
                    "ffmpeg",
                    "-i",
                    str(input_path),
                    "-ac",
                    "1",
                    "-ar",
                    "16000",
                    "-sample_fmt",
                    "s16",
                    "-y",
                    str(output_path),
                ],
                capture_output=True,
                text=True,
                timeout=300,
            )

            if result.returncode != 0:
                logger.error("ffmpeg conversion failed: %s", result.stderr)
                raise RuntimeError(f"Audio conversion failed: {result.stderr}")

            logger.info(
                "Audio converted: %s -> %s (%.2f MB)",
                input_path.name,
                output_path.name,
                output_path.stat().st_size / (1024**2),
            )
            return output_path

        except subprocess.TimeoutExpired as exc:
            output_path.unlink(missing_ok=True)
            raise RuntimeError("Audio conversion timed out (>5 min)") from exc
        except FileNotFoundError as exc:
            raise RuntimeError("ffmpeg not found — ensure ffmpeg is installed") from exc

    def transcribe(self, audio_path: Path) -> Transcription:
        model = self._ensure_model_loaded()

        logger.info("Starting transcription of '%s'", audio_path.name)

        initial_prompt = _INITIAL_PROMPTS.get(self._language)

        try:
            segments_iter, info = model.transcribe(
                str(audio_path),
                language=self._language,
                beam_size=self._beam_size,
                word_timestamps=True,
                initial_prompt=initial_prompt,
                condition_on_previous_text=True,
                vad_filter=True,
                vad_parameters={
                    "min_silence_duration_ms": 500,
                    "speech_pad_ms": 200,
                },
                compression_ratio_threshold=2.4,
                no_speech_threshold=0.5,
                log_prob_threshold=-0.8,
            )

            raw_segments: list[Segment] = list(segments_iter)

        except Exception as exc:
            logger.error("faster-whisper transcription failed: %s", exc)
            raise RuntimeError(f"Transcription failed: {exc}") from exc

        segments = self._parse_segments(raw_segments)
        full_text = " ".join(seg.text for seg in segments) if segments else ""
        detected_language = info.language or self._language

        duration = 0.0
        if segments:
            duration = max(seg.end_time for seg in segments)

        logger.info(
            "Transcription complete: %d segments, %.1f seconds, language=%s "
            "(prob=%.2f), duration=%.1fs",
            len(segments),
            duration,
            detected_language,
            info.language_probability,
            info.duration,
        )

        return Transcription(
            full_text=full_text,
            segments=segments,
            duration=duration,
            language=detected_language,
        )

    @staticmethod
    def _parse_segments(raw_segments: "list[Segment]") -> list[TranscriptionSegment]:
        parsed: list[TranscriptionSegment] = []

        for seg in raw_segments:
            text = seg.text.strip()
            if not text:
                continue

            parsed.append(
                TranscriptionSegment(
                    speaker="Speaker 1",
                    text=text,
                    start_time=round(seg.start, 2),
                    end_time=round(seg.end, 2),
                    confidence=round(seg.avg_logprob, 4),
                )
            )

        return parsed


whisper_transcriber = WhisperTranscriber()
