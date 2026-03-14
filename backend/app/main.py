import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1 import api_router
from app.core.config import settings
from app.services.task_manager import task_manager

logging.basicConfig(
    level=logging.DEBUG if settings.debug else logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)

logger = logging.getLogger(__name__)




@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
    logger.info("Starting AI Meeting Summarizer backend (local mode)...")

    try:
        await task_manager.connect()
        logger.info("Redis connection established")
    except Exception as exc:
        logger.error("Failed to connect to Redis: %s", exc)

    logger.info("Application startup complete")
    yield

    logger.info("Shutting down...")
    try:
        await task_manager.disconnect()
    except Exception as exc:
        logger.error("Error during Redis disconnect: %s", exc)

    logger.info("Shutdown complete")


app = FastAPI(
    title="AI Meeting Summarizer API",
    description=(
        "Fully local meeting transcription and summarization. Powered by OpenAI Whisper and Ollama."
    ),
    version="0.2.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix=settings.api_v1_prefix)


@app.get("/", tags=["root"])
async def root() -> dict[str, str]:
    return {
        "message": "AI Meeting Summarizer API",
        "version": "0.2.0",
        "docs": "/docs",
        "engine": "local (Whisper + Ollama)",
    }


@app.get("/health", tags=["health"])
async def health() -> dict[str, str]:
    return {"status": "healthy"}



@app.exception_handler(Exception)
async def global_exception_handler(request: object, exc: Exception) -> JSONResponse:
    logger.error("Unhandled exception: %s", exc, exc_info=True)

    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal Server Error",
            "message": "An unexpected error occurred",
            "detail": str(exc) if settings.debug else None,
        },
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.debug,
        log_level="debug" if settings.debug else "info",
    )
