from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from api.models import database
from api.models.schemas import AIInsightResponse
from api.services.database import get_db

router = APIRouter()


@router.get("/insights", response_model=list[AIInsightResponse])
async def get_ai_insights(
    min_severity: int | None = None,
    limit: int = Query(50, le=200),
    session: AsyncSession = Depends(get_db),
):
    query = select(database.AIInsight).order_by(database.AIInsight.created_at.desc())

    if min_severity:
        query = query.where(database.AIInsight.severity_score >= min_severity)

    query = query.limit(limit)

    result = await session.execute(query)
    insights = result.scalars().all()

    return [
        AIInsightResponse(
            id=i.id,
            log_id=i.log_id,
            severity_score=i.severity_score,
            root_cause=i.root_cause,
            recommended_action=i.recommended_action,
            created_at=i.created_at,
        )
        for i in insights
    ]


@router.get("/insights/latest")
async def get_latest_insights(
    limit: int = Query(10, le=50), session: AsyncSession = Depends(get_db)
):
    query = (
        select(database.LogEntry)
        .where(database.LogEntry.ai_severity_score.isnot(None))
        .order_by(database.LogEntry.ai_analyzed_at.desc())
        .limit(limit)
    )

    result = await session.execute(query)
    logs = result.scalars().all()

    return [
        {
            "log_id": log.id,
            "service": log.service,
            "severity": log.severity,
            "message": log.message[:200],
            "ai_severity_score": log.ai_severity_score,
            "ai_root_cause": log.ai_root_cause,
            "ai_recommended_action": log.ai_recommended_action,
            "analyzed_at": (
                log.ai_analyzed_at.isoformat() if log.ai_analyzed_at else None
            ),
        }
        for log in logs
    ]


@router.get("/insights/stats")
async def get_insight_stats(
    days: int = Query(7, le=30), session: AsyncSession = Depends(get_db)
):
    since = datetime.utcnow() - timedelta(days=days)

    count_query = select(func.count(database.AIInsight.id)).where(
        database.AIInsight.created_at >= since
    )
    result = await session.execute(count_query)
    total = result.scalar()

    avg_query = select(func.avg(database.AIInsight.severity_score)).where(
        database.AIInsight.created_at >= since
    )
    result = await session.execute(avg_query)
    avg_severity = result.scalar()

    return {
        "total_insights": total,
        "avg_severity_score": round(avg_severity or 0, 2),
        "period_days": days,
    }
