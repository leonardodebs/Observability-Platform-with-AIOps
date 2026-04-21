import json
import hashlib
import logging
from datetime import datetime
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from api.models import database
from api.services import bedrock

logger = logging.getLogger(__name__)


class LogIngestionService:
    def __init__(self):
        self.dedup_cache = {}
        self.dedup_window_seconds = 300

    async def ingest_log(
        self,
        session: AsyncSession,
        log_data: dict
    ) -> database.LogEntry:
        timestamp = self._parse_timestamp(log_data.get("timestamp"))
        severity = log_data.get("severity", "INFO")
        message = log_data.get("message", "")
        service = log_data.get("service", log_data.get("source", "unknown"))
        environment = log_data.get("environment", "production")
        hostname = log_data.get("hostname")
        metadata = log_data.get("metadata", {})

        log_entry = database.LogEntry(
            timestamp=timestamp,
            source=log_data.get("source", "unknown"),
            service=service,
            severity=severity,
            message=message,
            environment=environment,
            hostname=hostname,
            metadata=metadata
        )

        session.add(log_entry)
        await session.commit()
        await session.refresh(log_entry)

        if severity in ("ERROR", "CRITICAL"):
            await self._process_ai_analysis(session, log_entry, message, service, severity)

        return log_entry

    def _parse_timestamp(self, timestamp_str: Optional[str]) -> datetime:
        if not timestamp_str:
            return datetime.utcnow()

        try:
            if timestamp_str.endswith("Z"):
                timestamp_str = timestamp_str[:-1] + "+00:00"
            return datetime.fromisoformat(timestamp_str)
        except (ValueError, AttributeError):
            return datetime.utcnow()

    async def _process_ai_analysis(
        self,
        session: AsyncSession,
        log_entry: database.LogEntry,
        message: str,
        service: str,
        severity: str
    ) -> None:
        dedup_key = self._generate_dedup_key(service, message)

        if self._is_duplicate(dedup_key):
            logger.debug(f"Skipping duplicate log analysis: {dedup_key}")
            return

        result = await bedrock.analyze_log(message, service, severity)

        if result:
            log_entry.ai_severity_score = result.severity_score
            log_entry.ai_root_cause = result.root_cause
            log_entry.ai_recommended_action = result.recommended_action
            log_entry.ai_analyzed_at = datetime.utcnow()

            insight = database.AIInsight(
                log_id=log_entry.id,
                severity_score=result.severity_score,
                root_cause=result.root_cause,
                recommended_action=result.recommended_action,
                model_version="claude-3-haiku"
            )
            session.add(insight)

            await session.commit()
            logger.info(f"AI analysis completed for log {log_entry.id}")

        self._mark_analyzed(dedup_key)

    def _generate_dedup_key(self, service: str, message: str) -> str:
        content = f"{service}:{message[:100]}"
        return hashlib.md5(content.encode()).hexdigest()

    def _is_duplicate(self, dedup_key: str) -> bool:
        if dedup_key in self.dedup_cache:
            last_analyzed = self.dedup_cache[dedup_key]
            elapsed = (datetime.utcnow() - last_analyzed).total_seconds()
            return elapsed < self.dedup_window_seconds
        return False

    def _mark_analyzed(self, dedup_key: str) -> None:
        self.dedup_cache[dedup_key] = datetime.utcnow()

    async def search_logs(
        self,
        session: AsyncSession,
        service: Optional[str] = None,
        severity: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        search_query: Optional[str] = None,
        limit: int = 100,
        offset: int = 0
    ) -> list[database.LogEntry]:
        query = select(database.LogEntry)

        if service:
            query = query.where(database.LogEntry.service == service)
        if severity:
            query = query.where(database.LogEntry.severity == severity)
        if start_time:
            query = query.where(database.LogEntry.timestamp >= start_time)
        if end_time:
            query = query.where(database.LogEntry.timestamp <= end_time)
        if search_query:
            query = query.where(database.LogEntry.message.ilike(f"%{search_query}%"))

        query = query.order_by(database.LogEntry.timestamp.desc())
        query = query.limit(limit).offset(offset)

        result = await session.execute(query)
        return list(result.scalars().all())


log_ingestion_service = LogIngestionService()


async def ingest_log(session: AsyncSession, log_data: dict) -> database.LogEntry:
    return await log_ingestion_service.ingest_log(session, log_data)


async def search_logs(
    session: AsyncSession,
    service: Optional[str] = None,
    severity: Optional[str] = None,
    start_time: Optional[datetime] = None,
    end_time: Optional[datetime] = None,
    search_query: Optional[str] = None,
    limit: int = 100,
    offset: int = 0
) -> list[database.LogEntry]:
    return await log_ingestion_service.search_logs(
        session, service, severity, start_time, end_time, search_query, limit, offset
    )