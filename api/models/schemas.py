from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional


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
    cpu_usage: Optional[float] = None
    labels: Optional[dict] = None


class LogSubmit(BaseModel):
    timestamp: Optional[str] = None
    source: Optional[str] = None
    service: Optional[str] = None
    severity: str = Field(..., pattern="^(DEBUG|INFO|WARNING|ERROR|CRITICAL)$")
    message: str
    environment: Optional[str] = None
    hostname: Optional[str] = None
    metadata: Optional[dict] = None


class LogResponse(BaseModel):
    id: int
    timestamp: datetime
    source: str
    service: Optional[str]
    severity: str
    message: str
    environment: Optional[str]
    ai_severity_score: Optional[int] = None


class AlertRuleCreate(BaseModel):
    name: str
    metric: str
    condition: str
    threshold: float
    duration: int
    severity: str
    labels: Optional[dict] = None


class AlertRuleResponse(BaseModel):
    id: int
    name: str
    metric: str
    condition: str
    threshold: float
    duration: int
    severity: str
    labels: Optional[dict]
    enabled: bool
    created_at: datetime


class AlertRuleUpdate(BaseModel):
    enabled: Optional[bool] = None
    threshold: Optional[float] = None
    duration: Optional[int] = None


class AlertResponse(BaseModel):
    id: int
    rule_id: int
    rule_name: str
    severity: str
    status: str
    message: str
    labels: Optional[dict]
    fired_at: datetime
    resolved_at: Optional[datetime]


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
    resolved_at: Optional[datetime]
    mttr_minutes: Optional[float]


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
    current_value: Optional[float] = None


class SilenceRuleCreate(BaseModel):
    alert_name: str
    duration_minutes: int
    reason: Optional[str] = None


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