import json
import logging
from datetime import datetime
from typing import Any
from uuid import uuid4

import redis.asyncio as aioredis

from app.core.config import settings
from app.models.schemas import (
    ProcessingStage,
    Summary,
    TaskStatus,
    Transcription,
)

logger = logging.getLogger(__name__)


class TaskManager:

    def __init__(self) -> None:
        self.redis_url = settings.redis_url
        self.redis_client: aioredis.Redis | None = None  # type: ignore[type-arg]
        self.task_ttl = 86400  # 24 hours

        self.task_prefix = "task:"
        self.result_prefix = "result:"

    async def connect(self) -> None:
        if self.redis_client is None:
            try:
                self.redis_client = await aioredis.from_url(
                    self.redis_url,
                    encoding="utf-8",
                    decode_responses=True,
                )
                logger.info("Connected to Redis at %s", self.redis_url)
            except Exception as exc:
                logger.error("Failed to connect to Redis: %s", exc)
                raise

    async def disconnect(self) -> None:
        if self.redis_client:
            await self.redis_client.close()
            self.redis_client = None
            logger.info("Disconnected from Redis")

    async def _ensure_connected(self) -> None:
        if self.redis_client is None:
            await self.connect()

    def _task_key(self, task_id: str) -> str:
        return f"{self.task_prefix}{task_id}"

    def _result_key(self, task_id: str) -> str:
        return f"{self.result_prefix}{task_id}"

    async def create_task(self, filename: str) -> str:
        await self._ensure_connected()

        task_id = str(uuid4())
        now = datetime.utcnow().isoformat()

        task_data = {
            "task_id": task_id,
            "filename": filename,
            "status": TaskStatus.PENDING.value,
            "stage": None,
            "progress": 0,
            "message": "Task created",
            "error": None,
            "created_at": now,
            "updated_at": now,
        }

        if self.redis_client:
            await self.redis_client.setex(
                self._task_key(task_id),
                self.task_ttl,
                json.dumps(task_data),
            )

        logger.info("Task created: %s (file: %s)", task_id, filename)
        return task_id

    async def update_task_status(
        self,
        task_id: str,
        status: TaskStatus,
        stage: ProcessingStage | None = None,
        progress: int | None = None,
        message: str | None = None,
        error: str | None = None,
    ) -> None:
        await self._ensure_connected()

        task_data = await self.get_task(task_id)
        if not task_data:
            logger.warning("Cannot update non-existent task: %s", task_id)
            return

        task_data["status"] = status.value
        if stage is not None:
            task_data["stage"] = stage.value
        if progress is not None:
            task_data["progress"] = progress
        if message is not None:
            task_data["message"] = message
        if error is not None:
            task_data["error"] = error

        task_data["updated_at"] = datetime.utcnow().isoformat()

        if self.redis_client:
            await self.redis_client.setex(
                self._task_key(task_id),
                self.task_ttl,
                json.dumps(task_data),
            )

        logger.info("Task %s updated: status=%s, stage=%s", task_id, status.value, stage)

    async def get_task(self, task_id: str) -> dict[str, Any] | None:
        await self._ensure_connected()

        if self.redis_client:
            task_json = await self.redis_client.get(self._task_key(task_id))
            if task_json:
                return json.loads(task_json)

        return None

    async def store_result(
        self,
        task_id: str,
        transcription: Transcription,
        summary: Summary,
    ) -> None:
        await self._ensure_connected()

        result_data = {
            "task_id": task_id,
            "transcription": transcription.model_dump(),
            "summary": summary.model_dump(),
            "completed_at": datetime.utcnow().isoformat(),
        }

        if self.redis_client:
            await self.redis_client.setex(
                self._result_key(task_id),
                self.task_ttl,
                json.dumps(result_data),
            )

        await self.update_task_status(
            task_id=task_id,
            status=TaskStatus.COMPLETED,
            stage=ProcessingStage.DONE,
            progress=100,
            message="Processing completed successfully",
        )

        logger.info("Result stored for task: %s", task_id)

    async def get_result(self, task_id: str) -> dict[str, Any] | None:
        await self._ensure_connected()

        if self.redis_client:
            result_json = await self.redis_client.get(self._result_key(task_id))
            if result_json:
                return json.loads(result_json)

        return None

    async def delete_task(self, task_id: str) -> None:
        await self._ensure_connected()

        if self.redis_client:
            await self.redis_client.delete(
                self._task_key(task_id),
                self._result_key(task_id),
            )

        logger.info("Task deleted: %s", task_id)

    async def task_exists(self, task_id: str) -> bool:
        await self._ensure_connected()

        if self.redis_client:
            return bool(await self.redis_client.exists(self._task_key(task_id)))

        return False


task_manager = TaskManager()
