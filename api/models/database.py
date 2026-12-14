from sqlalchemy import (
    JSON,
    Boolean,
    Column,
    DateTime,
    Float,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.sql import func

Base = declarative_base()


class Metric(Base):
    __tablename__ = "metrics"

    id = Column(Integer, primary_key=True, autoincrement=True)
    source = Column(String(255), nullable=False)
    timestamp = Column(DateTime, nullable=False, index=True)
    cpu_usage = Column(Float, nullable=True)
    memory_total = Column(Float, nullable=True)
    memory_used = Column(Float, nullable=True)
    memory_percent = Column(Float, nullable=True)
    disk_total = Column(Float, nullable=True)
    disk_used = Column(Float, nullable=True)
    disk_percent = Column(Float, nullable=True)
    network_bytes_sent = Column(Integer, nullable=True)
    network_bytes_recv = Column(Integer, nullable=True)
    labels = Column(JSON, nullable=True)
    created_at = Column(DateTime, server_default=func.now())


class LogEntry(Base):
    __tablename__ = "logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    timestamp = Column(DateTime, nullable=False, index=True)
    source = Column(String(255), nullable=False)
    service = Column(String(255), nullable=True, index=True)
    severity = Column(String(50), nullable=False, index=True)
    message = Column(Text, nullable=False)
    environment = Column(String(50), nullable=True)
    hostname = Column(String(255), nullable=True)
    metadata = Column(JSON, nullable=True)
    ai_severity_score = Column(Integer, nullable=True)
    ai_root_cause = Column(Text, nullable=True)
    ai_recommended_action = Column(Text, nullable=True)
    ai_analyzed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, server_default=func.now())

    __table_args__ = (
        Index(
            "idx_logs_search",
            "message",
            postgresql_using="gin",
            postgresql_ops={"message": "gin_trgm_ops"},
        ),
        Index("idx_logs_service_severity", "service", "severity"),
    )


class AlertRule(Base):
    __tablename__ = "alert_rules"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(255), unique=True, nullable=False)
    metric = Column(String(100), nullable=False)
    condition = Column(String(50), nullable=False)
    threshold = Column(Float, nullable=False)
    duration = Column(Integer, nullable=False)
    severity = Column(String(50), nullable=False)
    labels = Column(JSON, nullable=True)
    enabled = Column(Boolean, default=True)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class Alert(Base):
    __tablename__ = "alerts"

    id = Column(Integer, primary_key=True, autoincrement=True)
    rule_id = Column(Integer, nullable=False)
    rule_name = Column(String(255), nullable=False)
    severity = Column(String(50), nullable=False)
    status = Column(String(50), nullable=False, default="firing")
    message = Column(Text, nullable=False)
    labels = Column(JSON, nullable=True)
    fired_at = Column(DateTime, nullable=False)
    resolved_at = Column(DateTime, nullable=True)
    silenced_until = Column(DateTime, nullable=True)
    created_at = Column(DateTime, server_default=func.now())

    __table_args__ = (
        Index("idx_alerts_status", "status"),
        Index("idx_alerts_fired", "fired_at"),
    )


class SilenceRule(Base):
    __tablename__ = "silence_rules"

    id = Column(Integer, primary_key=True, autoincrement=True)
    alert_name = Column(String(255), nullable=False)
    duration_minutes = Column(Integer, nullable=False)
    reason = Column(Text, nullable=True)
    created_at = Column(DateTime, server_default=func.now())
    expires_at = Column(DateTime, nullable=False)


class AIInsight(Base):
    __tablename__ = "ai_insights"

    id = Column(Integer, primary_key=True, autoincrement=True)
    log_id = Column(Integer, nullable=False)
    severity_score = Column(Integer, nullable=False)
    root_cause = Column(Text, nullable=False)
    recommended_action = Column(Text, nullable=False)
    model_version = Column(String(100), nullable=False)
    created_at = Column(DateTime, server_default=func.now())


class SLOConfiguration(Base):
    __tablename__ = "slo_configurations"

    id = Column(Integer, primary_key=True, autoincrement=True)
    service = Column(String(255), nullable=False)
    metric = Column(String(100), nullable=False)
    target_percent = Column(Float, nullable=False)
    window_days = Column(Integer, nullable=False)
    enabled = Column(Boolean, default=True)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    __table_args__ = (Index("idx_slo_service", "service"),)
