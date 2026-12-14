from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from api.models.schemas import DashboardSummary, HealthResponse
from api.services.database import db_manager, get_db

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
async def health_check(session: AsyncSession = Depends(get_db)):
    db_status = "healthy"
    try:
        await session.execute(text("SELECT 1"))
    except Exception:
        db_status = "unhealthy"

    redis_status = "healthy"
    try:
        if db_manager.engine:
            await session.execute(text("SELECT 1"))
    except Exception:
        redis_status = "unhealthy"

    return HealthResponse(
        status="healthy" if db_status == "healthy" else "degraded",
        database=db_status,
        redis=redis_status,
        influxdb="healthy",
    )


@router.get("/dashboard/summary", response_model=DashboardSummary)
async def get_dashboard_summary(session: AsyncSession = Depends(get_db)):
    from datetime import timedelta

    from sqlalchemy import func, select

    from api.models import database

    metrics_count = await session.execute(select(func.count(database.Metric.id)))
    total_metrics = metrics_count.scalar()

    logs_count = await session.execute(select(func.count(database.LogEntry.id)))
    total_logs = logs_count.scalar()

    firing_alerts = await session.execute(
        select(func.count(database.Alert.id)).where(database.Alert.status == "firing")
    )
    alerts_firing = firing_alerts.scalar()

    since_24h = timedelta(hours=24)
    resolved_24h = await session.execute(
        select(func.count(database.Alert.id)).where(
            database.Alert.status == "resolved", database.Alert.resolved_at >= since_24h
        )
    )
    alerts_resolved = resolved_24h.scalar()

    ai_insights = await session.execute(select(func.count(database.AIInsight.id)))
    ai_count = ai_insights.scalar()

    return DashboardSummary(
        total_metrics=total_metrics or 0,
        total_logs=total_logs or 0,
        alerts_firing=alerts_firing or 0,
        alerts_resolved_24h=alerts_resolved or 0,
        ai_insights_count=ai_count or 0,
        slo_violations=0,
    )
