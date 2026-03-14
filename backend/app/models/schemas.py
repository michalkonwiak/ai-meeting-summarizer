from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, Field


class TaskStatus(StrEnum):
    PENDING = "pending"
    PROCESSING = "processing"
    TRANSCRIBING = "transcribing"
    ANALYZING = "analyzing"
    COMPLETED = "completed"
    FAILED = "failed"


class ProcessingStage(StrEnum):
    CONVERTING_AUDIO = "converting_audio"
    LOADING_MODEL = "loading_model"
    TRANSCRIBING = "transcribing"
    DIARIZING = "diarizing"
    GENERATE_SUMMARY = "generate_summary"
    CLEANUP = "cleanup"
    DONE = "done"


class TranscriptionSegment(BaseModel):
    speaker: str = Field(..., description="Speaker identifier")
    text: str = Field(..., description="Transcribed text")
    start_time: float = Field(..., description="Start time in seconds")
    end_time: float = Field(..., description="End time in seconds")
    confidence: float | None = Field(None, description="Confidence score (0-1)")


class Transcription(BaseModel):
    full_text: str = Field(..., description="Complete transcription text")
    segments: list[TranscriptionSegment] = Field(
        default_factory=list, description="List of transcription segments with speakers"
    )
    duration: float | None = Field(None, description="Total audio duration in seconds")
    language: str | None = Field(None, description="Detected language")


class ActionItem(BaseModel):
    task: str = Field(..., description="Description of the task")
    assigned_to: str | None = Field(None, description="Person assigned to the task")
    deadline: str | None = Field(None, description="Deadline or due date")
    priority: str | None = Field(None, description="Priority level (high, medium, low)")


class Summary(BaseModel):
    overview: str = Field(..., description="Brief overview of the meeting")
    key_points: list[str] = Field(default_factory=list, description="Main discussion points")
    decisions: list[str] = Field(
        default_factory=list, description="Decisions made during the meeting"
    )
    action_items: list[ActionItem] = Field(
        default_factory=list, description="Action items and tasks"
    )
    participants: list[str] | None = Field(None, description="List of identified participants")


class UploadResponse(BaseModel):
    task_id: str = Field(..., description="Unique task identifier (UUID)")
    status: TaskStatus = Field(..., description="Current task status")
    message: str = Field(default="File uploaded successfully", description="Status message")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="Task creation time")


class TaskStatusResponse(BaseModel):
    task_id: str = Field(..., description="Unique task identifier")
    status: TaskStatus = Field(..., description="Current task status")
    stage: ProcessingStage | None = Field(None, description="Current processing stage")
    progress: int | None = Field(None, ge=0, le=100, description="Progress percentage (0-100)")
    message: str | None = Field(None, description="Status or error message")
    error: str | None = Field(None, description="Error message if task failed")
    created_at: datetime = Field(..., description="Task creation time")
    updated_at: datetime = Field(..., description="Last update time")


class TaskResultResponse(BaseModel):
    task_id: str = Field(..., description="Unique task identifier")
    status: TaskStatus = Field(..., description="Task status (should be 'completed')")
    transcription: Transcription = Field(..., description="Transcription result")
    summary: Summary = Field(..., description="AI-generated summary")
    created_at: datetime = Field(..., description="Task creation time")
    completed_at: datetime = Field(..., description="Task completion time")


class ErrorResponse(BaseModel):
    error: str = Field(..., description="Error type or code")
    message: str = Field(..., description="Human-readable error message")
    detail: str | None = Field(None, description="Additional error details")


class HealthResponse(BaseModel):
    status: str = Field(default="healthy", description="Service health status")
    version: str = Field(default="0.2.0", description="API version")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Current server time")
