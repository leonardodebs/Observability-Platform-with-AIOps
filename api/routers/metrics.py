from datetime import datetime, timedelta
from typing import Optional
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from influxdb_client.client.write_api import SYNCHRONOUS

from api.models import database
from api.models.schemas import (
    MetricsSubmit, MetricsResponse, HealthResponse, DashboardSummary
)
from api.services.database import get_db

router = APIRouter()


@router.post("/metrics", response_model=dict)
async def submit_metrics(
    payload: MetricsSubmit,
    session: AsyncSession = Depends(get_db)
):
    metrics = payload.metrics
    labels = payload.labels
    source = payload.source

    metric = database.Metric(
        source=source,
        timestamp=datetime.fromisoformat(metrics.timestamp.rstrip("Z")),
        cpu_usage=metrics.cpu.get("usage_percent"),
        memory_total=metrics.memory.get("total"),
        memory_used=metrics.memory.get("used"),
        memory_percent=metrics.memory.get("percent"),
        disk_total=metrics.disk.get("total"),
        disk_used=metrics.disk.get("used"),
        disk_percent=metrics.disk.get("percent"),
        network_bytes_sent=metrics.network.get("bytes_sent"),
        network_bytes_recv=metrics.network.get("bytes_recv"),
        labels=labels
    )

    session.add(metric)
    await session.commit()
    await session.refresh(metric)

    return {"id": metric.id, "status": "accepted"}


@router.get("/metrics", response_model=list[MetricsResponse])
async def get_metrics(
    source: Optional[str] = None,
    limit: int = Query(100, le=1000),
    offset: int = 0,
    session: AsyncSession = Depends(get_db)
):
    query = select(database.Metric)

    if source:
        query = query.where(database.Metric.source == source)

    query = query.order_by(database.Metric.timestamp.desc())
    query = query.limit(limit).offset(offset)

    result = await session.execute(query)
    metrics = result.scalars().all()

    return [
        MetricsResponse(
            id=m.id,
            source=m.source,
            timestamp=m.timestamp,
            cpu_usage=m.cpu_usage,
            labels=m.labels
        )
        for m in metrics
    ]


@router.get("/metrics/latest")
async def get_latest_metrics(
    source: Optional[str] = None,
    session: AsyncSession = Depends(get_db)
):
    query = select(database.Metric)

    if source:
        query = query.where(database.Metric.source == source)

    query = query.order_by(database.Metric.timestamp.desc()).limit(1)

    result = await session.execute(query)
    metric = result.scalar_one_or_none()

    if not metric:
        raise HTTPException(status_code=404, detail="No metrics found")

    return {
        "source": metric.source,
        "timestamp": metric.timestamp.isoformat(),
        "cpu_usage": metric.cpu_usage,
        "memory_percent": metric.memory_percent,
        "disk_percent": metric.disk_percent
    }


@router.get("/metrics/aggregate")
async def get_metrics_aggregate(
    source: str,
    interval: str = "5m",
    session: AsyncSession = Depends(get_db)
):
    interval_map = {
        "1m": 1,
        "5m": 5,
        "15m": 15,
        "1h": 60,
        "24h": 1440
    }
    minutes = interval_map.get(interval, 5)

    since = datetime.utcnow() - timedelta(minutes=minutes)

    query = select(database.Metric).where(
        database.Metric.source == source,
        database.Metric.timestamp >= since
    )

    result = await session.execute(query)
    metrics = result.scalars().all()

    if not metrics:
        return {"source": source, "avg_cpu": 0, "avg_memory": 0, "max_cpu": 0, "max_memory": 0}

    avg_cpu = sum(m.cpu_usage or 0 for m in metrics) / len(metrics)
    avg_mem = sum(m.memory_percent or 0 for m in metrics) / len(metrics)
    max_cpu = max(m.cpu_usage or 0 for m in metrics)
    max_mem = max(m.memory_percent or 0 for m in metrics)

    return {
        "source": source,
        "avg_cpu": round(avg_cpu, 2),
        "avg_memory": round(avg_mem, 2),
        "max_cpu": round(max_cpu, 2),
        "max_memory": round(max_mem, 2)
    }