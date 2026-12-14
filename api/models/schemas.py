from datetime import datetime

from pydantic import BaseModel, Field


class MetricsPayload(BaseModel):
    timestamp: str
    cpu: dict
    memory: dict
    disk: dict
    network: dict


class MetricsSubmit(BaseModel):
    metrics: MetricsPayload
    labels: dict = {}
    source: str


class MetricsResponse(BaseModel):
    id: int
    source: str
    timestamp: datetime
    cpu_usage: float | None = None
    labels: dict | None = None


class LogSubmit(BaseModel):
    timestamp: str | None = None
    source: str | None = None
    service: str | None = None
    severity: str = Field(..., pattern="^(DEBUG|INFO|WARNING|ERROR|CRITICAL)$")
    message: str
    environment: str | None = None
    hostname: str | None = None
    metadata: dict | None = None


class LogResponse(BaseModel):
    id: int
    timestamp: datetime
    source: str
    service: str | None
    severity: str
    message: str
    environment: str | None
    ai_severity_score: int | None = None


class AlertRuleCreate(BaseModel):
    name: str
    metric: str
    condition: str
    threshold: float
    duration: int
    severity: str
    labels: dict | None = None


class AlertRuleResponse(BaseModel):
    id: int
    name: str
    metric: str
    condition: str
    threshold: float
    duration: int
    severity: str
    labels: dict | None
    enabled: bool
    created_at: datetime


class AlertRuleUpdate(BaseModel):
    enabled: bool | None = None
    threshold: float | None = None
    duration: int | None = None


class AlertResponse(BaseModel):
    id: int
    rule_id: int
    rule_name: str
    severity: str
    status: str
    message: str
    labels: dict | None
    fired_at: datetime
    resolved_at: datetime | None


class AIInsightResponse(BaseModel):
    id: int
    log_id: int
    severity_score: int
    root_cause: str
    recommended_action: str
    created_at: datetime


class AlertHistoryResponse(BaseModel):
    alert_id: int
    rule_name: str
    severity: str
    message: str
    fired_at: datetime
    resolved_at: datetime | None
    mttr_minutes: float | None


class SLOConfigCreate(BaseModel):
    service: str
    metric: str
    target_percent: float
    window_days: int = 30


class SLOConfigResponse(BaseModel):
    id: int
    service: str
    metric: str
    target_percent: float
    window_days: int
    enabled: bool
    current_value: float | None = None


class SilenceRuleCreate(BaseModel):
    alert_name: str
    duration_minutes: int
    reason: str | None = None


class DashboardSummary(BaseModel):
    total_metrics: int
    total_logs: int
    alerts_firing: int
    alerts_resolved_24h: int
    ai_insights_count: int
    slo_violations: int


class HealthResponse(BaseModel):
    status: str
    database: str
    redis: str
    influxdb: str
