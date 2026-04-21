import os
import json
import logging
from typing import Optional

import redis.asyncio as redis

logger = logging.getLogger(__name__)


class RedisService:
    def __init__(self):
        self.client: Optional[redis.Redis] = None
        self.stream_name = "logs:ingest"

    async def init(self, redis_url: str) -> None:
        self.client = await redis.from_url(
            redis_url,
            encoding="utf-8",
            decode_responses=True
        )
        logger.info("Redis service initialized")

    async def close(self) -> None:
        if self.client:
            await self.client.close()

    async def publish_log(self, log_data: dict) -> bool:
        if not self.client:
            return False

        try:
            message = {
                "timestamp": log_data.get("timestamp", ""),
                "source": log_data.get("source", ""),
                "service": log_data.get("service", ""),
                "severity": log_data.get("severity", ""),
                "message": log_data.get("message", ""),
                "environment": log_data.get("environment", ""),
                "hostname": log_data.get("hostname", ""),
                "metadata": json.dumps(log_data.get("metadata", {}))
            }

            await self.client.xadd(self.stream_name, message)
            return True
        except Exception as e:
            logger.error(f"Failed to publish log to Redis: {e}")
            return False

    async def get_stream_length(self) -> int:
        if not self.client:
            return 0

        try:
            return await self.client.xlen(self.stream_name)
        except Exception:
            return 0

    async def read_logs(
        self,
        count: int = 100,
        last_id: str = "0"
    ) -> list[dict]:
        if not self.client:
            return []

        try:
            messages = await self.client.xread(
                {self.stream_name: last_id},
                count=count
            )

            logs = []
            for stream, entries in messages:
                for msg_id, fields in entries:
                    fields["id"] = msg_id
                    if fields.get("metadata"):
                        fields["metadata"] = json.loads(fields["metadata"])
                    logs.append(fields)

            return logs
        except Exception as e:
            logger.error(f"Failed to read logs from Redis: {e}")
            return []

    async def acknowledge_log(self, message_id: str) -> bool:
        if not self.client:
            return False

        try:
            await self.client.xdel(self.stream_name, message_id)
            return True
        except Exception as e:
            logger.error(f"Failed to acknowledge log: {e}")
            return False


redis_service = RedisService()


async def get_redis() -> redis.Redis:
    return redis_service.client


async def init_redis() -> None:
    redis_url = os.getenv(
        "REDIS_URL",
        "redis://:observeiq_secret@localhost:6379"
    )
    await redis_service.init(redis_url)


async def close_redis() -> None:
    await redis_service.close()