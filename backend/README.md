# AI Meeting Summarizer - Backend

Backend API for local meeting transcription and summarization using OpenAI Whisper and Ollama. No cloud services required.

## Features

- **File Upload**: Accept audio files up to 200 MB
- **Local Transcription**: OpenAI Whisper for speech-to-text with timestamps
- **Local Summarization**: Ollama (LLM) for intelligent summaries, action items, and decisions
- **Async Processing**: Non-blocking file processing with FastAPI BackgroundTasks
- **Progress Tracking**: Real-time status updates via Redis + polling

## Tech Stack

- **Framework**: FastAPI
- **Transcription**: OpenAI Whisper (local, GPU-accelerated if available)
- **Summarization**: Ollama (local LLM, default: llama3.1:8b)
- **Task State**: Redis
- **Audio Conversion**: ffmpeg
- **Package Manager**: uv
- **Code Quality**: ruff, mypy

## Prerequisites

- Python 3.13+
- uv (package manager)
- Redis server
- ffmpeg
- Ollama (with a model pulled, e.g. `ollama pull llama3.1:8b`)

## Installation

### 1. Install uv

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

### 2. Create virtual environment and install dependencies

```bash
cd backend
uv venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
uv pip install -e ".[dev]"
```

### 3. Configure environment variables

```bash
cp .env.example .env
```

Review `.env` and adjust settings if needed:

```env
# Whisper
WHISPER_MODEL=base          # tiny, base, small, medium, large, turbo
WHISPER_LANGUAGE=pl
WHISPER_DEVICE=auto         # auto, cpu, cuda

# Ollama
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3.1:8b
OLLAMA_TIMEOUT=300
SUMMARY_LANGUAGE=pl

# Redis
REDIS_URL=redis://localhost:6379/0

# Uploads
MAX_UPLOAD_SIZE=209715200   # 200 MB
ALLOWED_AUDIO_FORMATS=.mp3,.wav,.m4a,.ogg,.flac,.webm
```

### 4. Start Redis

```bash
docker run -d -p 6379:6379 --name redis redis:7-alpine
```

### 5. Start Ollama

```bash
ollama serve
ollama pull llama3.1:8b
```

## Running the Application

### Development mode (with auto-reload)

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Production mode

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
```

The API will be available at:
- API: http://localhost:8000
- Interactive docs: http://localhost:8000/docs
- Alternative docs: http://localhost:8000/redoc

## Project Structure

```
backend/
|-- app/
|   |-- __init__.py
|   |-- main.py                          # FastAPI application entry point
|   |-- api/
|   |   +-- v1/
|   |       |-- __init__.py
|   |       +-- endpoints/
|   |           +-- meetings.py          # API endpoints
|   |-- core/
|   |   +-- config.py                    # Configuration and settings
|   |-- models/
|   |   +-- schemas.py                   # Pydantic models
|   +-- services/
|       |-- whisper_transcriber.py       # Local Whisper transcription
|       |-- llm_summarizer.py            # Local LLM summarization (Ollama)
|       +-- task_manager.py              # Redis task management
|-- pyproject.toml
|-- Dockerfile
|-- .env.example
+-- README.md
```

## API Endpoints

### Health Check

```
GET /health

Response:
{
  "status": "healthy",
  "version": "0.2.0",
  "timestamp": "2025-01-15T10:30:00"
}
```

### Upload Meeting Audio

```
POST /api/v1/meetings/upload
Content-Type: multipart/form-data

file: <audio_file>

Response (202):
{
  "task_id": "uuid-1234-5678",
  "status": "pending",
  "message": "File uploaded successfully. Processing started.",
  "created_at": "2025-01-15T10:30:00"
}
```

### Get Task Status

```
GET /api/v1/meetings/status/{task_id}

Response (Processing):
{
  "task_id": "uuid-1234",
  "status": "transcribing",
  "stage": "transcribing",
  "progress": 20,
  "message": "Transcribing audio (this may take a few minutes)...",
  "created_at": "2025-01-15T10:30:00",
  "updated_at": "2025-01-15T10:35:00"
}

Response (Completed):
{
  "task_id": "uuid-1234",
  "status": "completed",
  "stage": "done",
  "progress": 100,
  "message": "Processing completed"
}
```

**Task Statuses**: `pending`, `processing`, `transcribing`, `analyzing`, `completed`, `failed`

**Processing Stages**: `converting_audio`, `loading_model`, `transcribing`, `generate_summary`, `cleanup`, `done`

### Get Task Result

```
GET /api/v1/meetings/result/{task_id}

Response:
{
  "task_id": "uuid-1234",
  "status": "completed",
  "transcription": {
    "full_text": "...",
    "segments": [
      {
        "speaker": "Speaker 1",
        "text": "Hello everyone...",
        "start_time": 0.0,
        "end_time": 3.5,
        "confidence": 0.95
      }
    ],
    "duration": 3600.0,
    "language": "pl"
  },
  "summary": {
    "overview": "Meeting summary...",
    "key_points": ["Point 1", "Point 2"],
    "decisions": ["Decision 1"],
    "action_items": [
      {
        "task": "Complete the report",
        "assigned_to": "John",
        "deadline": "2025-01-20",
        "priority": "high"
      }
    ],
    "participants": ["John", "Mary"]
  },
  "created_at": "2025-01-15T10:30:00",
  "completed_at": "2025-01-15T10:45:00"
}
```

## Processing Pipeline

1. **Upload** -- Client uploads audio file via `/upload`
2. **Convert** -- ffmpeg converts audio to 16kHz mono WAV for Whisper
3. **Transcribe** -- Whisper runs local speech-to-text
4. **Summarize** -- Ollama LLM analyzes transcription and generates structured summary
5. **Store** -- Results stored in Redis
6. **Cleanup** -- Temporary audio files deleted

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `WHISPER_MODEL` | Whisper model size | `base` |
| `WHISPER_LANGUAGE` | Transcription language | `pl` |
| `WHISPER_DEVICE` | Inference device (auto/cpu/cuda) | `auto` |
| `OLLAMA_BASE_URL` | Ollama API URL | `http://localhost:11434` |
| `OLLAMA_MODEL` | LLM model for summarization | `llama3.1:8b` |
| `OLLAMA_TIMEOUT` | LLM request timeout (seconds) | `300` |
| `SUMMARY_LANGUAGE` | Language for generated summaries | `pl` |
| `REDIS_URL` | Redis connection URL | `redis://localhost:6379/0` |
| `MAX_UPLOAD_SIZE` | Max file size in bytes | `209715200` (200 MB) |
| `ALLOWED_AUDIO_FORMATS` | Allowed file extensions | `.mp3,.wav,.m4a,.ogg,.flac,.webm` |
| `TEMP_UPLOAD_DIR` | Temporary upload directory | `./temp_uploads` |
| `TRANSCRIPTION_TIMEOUT` | Processing timeout (seconds) | `1800` |

## Code Quality

```bash
# Linting
ruff check .
ruff check . --fix

# Formatting
ruff format .

# Type checking
mypy app

# All checks
ruff check . && ruff format --check . && mypy app
```

## Troubleshooting

### Ollama not responding
- Ensure Ollama is running: `curl http://localhost:11434/api/tags`
- Start with: `ollama serve`
- Check model is pulled: `ollama list`

### Redis connection error
- Ensure Redis is running: `redis-cli ping` (should return `PONG`)
- Check `REDIS_URL` in `.env`

### Slow transcription
- Use a smaller Whisper model: `WHISPER_MODEL=tiny`
- Use GPU: `WHISPER_DEVICE=cuda` (requires CUDA toolkit)
- Larger models are more accurate but significantly slower

### File upload fails
- Check file size (max 200 MB by default)
- Verify file format is in `ALLOWED_AUDIO_FORMATS`

## License

MIT
