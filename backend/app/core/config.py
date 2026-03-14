from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_env: str = Field(default="development", description="Application environment")
    debug: bool = Field(default=True, description="Debug mode")
    api_v1_prefix: str = Field(default="/api/v1", description="API v1 prefix")
    allowed_origins: str = Field(
        default="http://localhost:3000,http://127.0.0.1:3000",
        description="Comma-separated list of allowed CORS origins",
    )

    whisper_model: str = Field(
        default="medium",
        description="Whisper model size: tiny, base, small, medium, large, turbo",
    )
    whisper_language: str = Field(
        default="pl",
        description="Language code for Whisper transcription (ISO 639-1)",
    )
    whisper_device: str = Field(
        default="auto",
        description="Device for Whisper inference: auto, cpu, cuda",
    )
    whisper_compute_type: str = Field(
        default="int8_float16",
        description="CTranslate2 compute type: int8_float16, int8, float16, float32",
    )
    whisper_beam_size: int = Field(
        default=5,
        description="Beam size for decoding (higher = better quality, more VRAM)",
    )

    diarization_device: str = Field(
        default="auto",
        description="Device for speaker diarization: auto, cpu, cuda",
    )
    diarization_max_speakers: int = Field(
        default=8,
        description="Maximum number of speakers to detect in auto-detection",
    )

    ollama_base_url: str = Field(
        default="http://localhost:11434",
        description="Ollama API base URL",
    )
    ollama_model: str = Field(
        default="llama3.1:8b",
        description="Ollama model name for summarization",
    )
    ollama_timeout: int = Field(
        default=300,
        description="Ollama request timeout in seconds",
    )
    summary_language: str = Field(
        default="pl",
        description="Language for generated summaries (ISO 639-1)",
    )

    redis_url: str = Field(default="redis://localhost:6379/0", description="Redis URL")

    max_upload_size: int = Field(
        default=209715200, description="Maximum file upload size in bytes (200 MB)"
    )
    allowed_audio_formats: str = Field(
        default=".mp3,.wav,.m4a,.ogg,.flac,.webm",
        description="Comma-separated list of allowed audio formats",
    )
    temp_upload_dir: str = Field(default="./temp_uploads", description="Temporary upload directory")

    transcription_timeout: int = Field(
        default=1800, description="Transcription timeout in seconds (30 minutes for large files)"
    )

    @property
    def allowed_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.allowed_origins.split(",")]

    @property
    def allowed_audio_formats_list(self) -> list[str]:
        return [fmt.strip() for fmt in self.allowed_audio_formats.split(",")]


settings = Settings()
