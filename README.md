# AI Meeting Summarizer

A local-first, privacy-focused web application for automated meeting transcription and summarization. The entire AI pipeline runs on your hardware—zero cloud dependencies, no API keys, and complete data privacy.

## Application Overview

<picture>
  <source media="(prefers-color-scheme: dark)" srcset=".github/assets/screenshot_1.png">
  <img alt="AI Meeting Summarizer Main Screen" src=".github/assets/screenshot_1.png" width="800">
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset=".github/assets/screenshot_2.png">
  <img alt="AI Meeting Summarizer Processing" src=".github/assets/screenshot_2.png" width="800">
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset=".github/assets/screenshot_3.png">
  <img alt="AI Meeting Summarizer Summary Screen" src=".github/assets/screenshot_3.png" width="800">
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset=".github/assets/screenshot_4.png">
  <img alt="AI Meeting Summarizer Action List Screen" src=".github/assets/screenshot_4.png" width="800">
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset=".github/assets/screenshot_5.png">
  <img alt="AI Meeting Summarizer Transcript Screen" src=".github/assets/screenshot_5.png" width="800">
</picture>


## Core Features

- **Local AI Pipeline**: Leverages OpenAI Whisper for timestamped transcription and Ollama (Local LLMs) for summarization.
- **Audio Processing**: Supports uploads up to 200MB (.mp3, .wav, .m4a, .ogg, .flac, .webm).
- **Intelligent Extraction**: Automatically identifies key discussion points, extracts action items (tasks, assignees, deadlines), and logs decisions.
- **Frictionless UX**: Real-time polling for task status and one-click clipboard export.

## Architecture & Tech Stack

```
+-----------------+
|   Next.js 14    |
|   Frontend      | -------+
+-----------------+        |
                           | HTTP/REST
+-----------------+        |
|   FastAPI       | <------+
|   Backend       |
+-----------------+
        |
        +---> Redis (Task Queue / State Management)
        |
        +---> Whisper (Local Transcription Engine)
        |
        +---> Ollama (Local LLM / Summarization)
```

## Tech Stack

### Backend
- **Framework**: Python 3.13, FastAPI
- **Package Manager**: uv
- **Transcription**: Whisper (local)
- **Summarization**: Ollama (local LLM)
- **Task State**: Redis
- **Quality**: ruff, mypy

### Frontend
- **Framework**: Next.js 14 (App Router)
- **Language**: TypeScript
- **Styling**: Tailwind CSS
- **UI Components**: shadcn/ui

## Prerequisites

Ensure you have the following installed on your host machine:
- Python 3.13+ & uv
- Node.js 20+
- Docker (for Redis)
- FFmpeg (for audio conversion)
- Ollama (local LLM runtime)

## Quick Start

### 1. Automated Setup (Recommended)
Clone the repository and run the bootstrap script. This handles dependencies, starts Redis/Ollama, and boots both application layers.

```bash
git clone <repository-url>
cd ai-meeting-summarizer
./start.sh
```

### 2. Manual Setup
If you prefer to run services individually:

<details><summary><b>Click to expand manual setup instructions</b></summary>

**Infrastructure:**
```bash
docker run -d -p 6379:6379 --name redis redis:7-alpine
ollama serve
ollama pull llama3.1:8b
```

**Backend:**
```bash
cd backend
uv venv
source .venv/bin/activate
uv pip install -e ".[dev]"
cp .env.example .env
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

**Frontend:**
```bash
cd frontend
npm install
cp .env.example .env.local
npm run dev
```
</details>

## Access Points

- **Frontend UI**: http://localhost:3000
- **Backend API / Swagger Docs**: http://localhost:8000/docs
- **Ollama Runtime**: http://localhost:11434

## Configuration

Environment variables dictate the application's behavior. Copy `.env.example` to `.env` in their respective directories.

**Backend (`backend/.env`):**
```env
WHISPER_MODEL=base          # Options: tiny, base, small, medium, large, turbo
WHISPER_LANGUAGE=en         # Target language for transcription
WHISPER_DEVICE=auto         # auto, cpu, cuda (requires NVIDIA GPU)

OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3.1:8b

REDIS_URL=redis://localhost:6379/0
```

**Frontend (`frontend/.env.local`):**
```env
NEXT_PUBLIC_API_URL=http://localhost:8000
```

## API Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | System health check. |
| POST | `/api/v1/meetings/upload` | Upload audio (Multipart form). Returns a task_id (HTTP 202). |
| GET | `/api/v1/meetings/status/{task_id}` | Poll task progression (pending, transcribing, completed). |
| GET | `/api/v1/meetings/result/{task_id}` | Fetch final transcription, key points, action items, and decisions. |

## Development Workflow

We utilize a Makefile to standardize development tasks. Run `make help` to see all available commands.

```bash
make setup          # Complete environment setup & model pulling
make dev            # Start the entire local stack
make check          # Run all quality checks (lint, format, typecheck)
make docker-up      # Run infrastructure via Docker Compose
```

## Troubleshooting

- **Ollama Unresponsive**: Verify the daemon is running (`curl http://localhost:11434/api/tags`) and the model is pulled (`ollama list`).
- **Slow Transcription**: Fall back to a smaller Whisper model (`WHISPER_MODEL=tiny`) or ensure CUDA is enabled in your environment (`WHISPER_DEVICE=cuda`).
- **Redis Connection Refused**: Ensure the Docker container is running (`docker ps | grep redis`).

## License

MIT