from datetime import datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from api.models import database
from api.models.schemas import LogResponse, LogSubmit
from api.services import ingestion
from api.services.database import get_db
from api.services.redis import redis_service

router = APIRouter()


@router.post("/logs", response_model=dict)
async def submit_log(payload: LogSubmit, session: AsyncSession = Depends(get_db)):
    log_data = payload.model_dump()
    log_entry = await ingestion.ingest_log(session, log_data)

    await redis_service.publish_log(log_data)

    return {"id": log_entry.id, "status": "accepted"}


@router.get("/logs", response_model=list[LogResponse])
async def get_logs(
    service: str | None = None,
    severity: str | None = None,
    start_time: datetime | None = None,
    end_time: datetime | None = None,
    search: str | None = None,
    limit: int = Query(100, le=1000),
    offset: int = Query(0, ge=0),
    session: AsyncSession = Depends(get_db),
):
    logs = await ingestion.search_logs(
        session=session,
        service=service,
        severity=severity,
        start_time=start_time,
        end_time=end_time,
        search_query=search,
        limit=limit,
        offset=offset,
    )

    return [
        LogResponse(
            id=log.id,
            timestamp=log.timestamp,
            source=log.source,
            service=log.service,
            severity=log.severity,
            message=log.message[:200],
            environment=log.environment,
            ai_severity_score=log.ai_severity_score,
        )
        for log in logs
    ]


@router.get("/logs/{log_id}")
async def get_log(log_id: int, session: AsyncSession = Depends(get_db)):
    log = await session.get(database.LogEntry, log_id)
    if not log:
        return {"error": "Log not found"}, 404

    return {
        "id": log.id,
        "timestamp": log.timestamp.isoformat(),
        "source": log.source,
        "service": log.service,
        "severity": log.severity,
        "message": log.message,
        "environment": log.environment,
        "hostname": log.hostname,
        "metadata": log.metadata,
        "ai_analysis": (
            {
                "severity_score": log.ai_severity_score,
                "root_cause": log.ai_root_cause,
                "recommended_action": log.ai_recommended_action,
                "analyzed_at": (
                    log.ai_analyzed_at.isoformat() if log.ai_analyzed_at else None
                ),
            }
            if log.ai_severity_score
            else None
        ),
    }


@router.get("/logs/stats/summary")
async def get_log_stats(session: AsyncSession = Depends(get_db)):
    count_query = select(func.count(database.LogEntry.id))
    result = await session.execute(count_query)
    total = result.scalar()

    severity_query = select(
        database.LogEntry.severity, func.count(database.LogEntry.id)
    ).group_by(database.LogEntry.severity)
    result = await session.execute(severity_query)
    by_severity = {row[0]: row[1] for row in result.all()}

    return {"total": total, "by_severity": by_severity}
