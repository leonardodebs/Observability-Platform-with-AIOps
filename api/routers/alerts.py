from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from api.models import database
from api.models.schemas import (
    AlertResponse,
    AlertRuleCreate,
    AlertRuleResponse,
    AlertRuleUpdate,
    SilenceRuleCreate,
)
from api.services import alerting as alerting_service
from api.services.database import get_db

router = APIRouter()


@router.get("/alert-rules", response_model=list[AlertRuleResponse])
async def get_alert_rules(
    enabled: bool | None = None, session: AsyncSession = Depends(get_db)
):
    query = select(database.AlertRule)

    if enabled is not None:
        query = query.where(database.AlertRule.enabled == enabled)

    result = await session.execute(query)
    rules = result.scalars().all()

    return [
        AlertRuleResponse(
            id=r.id,
            name=r.name,
            metric=r.metric,
            condition=r.condition,
            threshold=r.threshold,
            duration=r.duration,
            severity=r.severity,
            labels=r.labels,
            enabled=r.enabled,
            created_at=r.created_at,
        )
        for r in rules
    ]


@router.post("/alert-rules", response_model=AlertRuleResponse)
async def create_alert_rule(
    rule: AlertRuleCreate, session: AsyncSession = Depends(get_db)
):
    existing = await session.execute(
        select(database.AlertRule).where(database.AlertRule.name == rule.name)
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Rule name already exists")

    db_rule = database.AlertRule(
        name=rule.name,
        metric=rule.metric,
        condition=rule.condition,
        threshold=rule.threshold,
        duration=rule.duration,
        severity=rule.severity,
        labels=rule.labels,
    )

    session.add(db_rule)
    await session.commit()
    await session.refresh(db_rule)

    return AlertRuleResponse(
        id=db_rule.id,
        name=db_rule.name,
        metric=db_rule.metric,
        condition=db_rule.condition,
        threshold=db_rule.threshold,
        duration=db_rule.duration,
        severity=db_rule.severity,
        labels=db_rule.labels,
        enabled=db_rule.enabled,
        created_at=db_rule.created_at,
    )


@router.patch("/alert-rules/{rule_id}", response_model=AlertRuleResponse)
async def update_alert_rule(
    rule_id: int, updates: AlertRuleUpdate, session: AsyncSession = Depends(get_db)
):
    rule = await session.get(database.AlertRule, rule_id)
    if not rule:
        raise HTTPException(status_code=404, detail="Alert rule not found")

    if updates.enabled is not None:
        rule.enabled = updates.enabled
    if updates.threshold is not None:
        rule.threshold = updates.threshold
    if updates.duration is not None:
        rule.duration = updates.duration

    await session.commit()
    await session.refresh(rule)

    return AlertRuleResponse(
        id=rule.id,
        name=rule.name,
        metric=rule.metric,
        condition=rule.condition,
        threshold=rule.threshold,
        duration=rule.duration,
        severity=rule.severity,
        labels=rule.labels,
        enabled=rule.enabled,
        created_at=rule.created_at,
    )


@router.delete("/alert-rules/{rule_id}")
async def delete_alert_rule(rule_id: int, session: AsyncSession = Depends(get_db)):
    rule = await session.get(database.AlertRule, rule_id)
    if not rule:
        raise HTTPException(status_code=404, detail="Alert rule not found")

    await session.delete(rule)
    await session.commit()

    return {"status": "deleted"}


@router.get("/alerts", response_model=list[AlertResponse])
async def get_alerts(
    status: str | None = None,
    limit: int = Query(100, le=1000),
    offset: int = Query(0, ge=0),
    session: AsyncSession = Depends(get_db),
):
    query = select(database.Alert)

    if status:
        query = query.where(database.Alert.status == status)

    query = query.order_by(database.Alert.fired_at.desc())
    query = query.limit(limit).offset(offset)

    result = await session.execute(query)
    alerts = result.scalars().all()

    return [
        AlertResponse(
            id=a.id,
            rule_id=a.rule_id,
            rule_name=a.rule_name,
            severity=a.severity,
            status=a.status,
            message=a.message,
            labels=a.labels,
            fired_at=a.fired_at,
            resolved_at=a.resolved_at,
        )
        for a in alerts
    ]


@router.post("/alerts/{alert_id}/resolve")
async def resolve_alert(alert_id: int, session: AsyncSession = Depends(get_db)):
    success = await alerting_service.resolve_alert(session, alert_id)
    if not success:
        raise HTTPException(
            status_code=404, detail="Alert not found or already resolved"
        )

    return {"status": "resolved", "alert_id": alert_id}


@router.get("/alerts/history")
async def get_alert_history(
    service: str | None = None,
    days: int = Query(30, le=365),
    session: AsyncSession = Depends(get_db),
):
    since = datetime.utcnow() - timedelta(days=days)

    query = select(database.Alert).where(database.Alert.fired_at >= since)

    if service:
        query = query.where(database.Alert.rule_name.ilike(f"%{service}%"))

    query = query.order_by(database.Alert.fired_at.desc())

    result = await session.execute(query)
    alerts = result.scalars().all()

    history = []
    for alert in alerts:
        mttr = None
        if alert.resolved_at:
            mttr = (alert.resolved_at - alert.fired_at).total_seconds() / 60

        history.append(
            {
                "alert_id": alert.id,
                "rule_name": alert.rule_name,
                "severity": alert.severity,
                "message": alert.message,
                "fired_at": alert.fired_at.isoformat(),
                "resolved_at": (
                    alert.resolved_at.isoformat() if alert.resolved_at else None
                ),
                "mttr_minutes": round(mttr, 2) if mttr else None,
            }
        )

    return history


@router.post("/silence", response_model=dict)
async def create_silence_rule(
    silence: SilenceRuleCreate, session: AsyncSession = Depends(get_db)
):
    expires_at = datetime.utcnow() + timedelta(minutes=silence.duration_minutes)

    rule = database.SilenceRule(
        alert_name=silence.alert_name,
        duration_minutes=silence.duration_minutes,
        reason=silence.reason,
        expires_at=expires_at,
    )

    session.add(rule)
    await session.commit()
    await session.refresh(rule)

    return {"id": rule.id, "expires_at": expires_at.isoformat()}
