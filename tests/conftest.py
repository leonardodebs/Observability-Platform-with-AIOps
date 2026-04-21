import pytest
import pytest_asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime
import os

os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///:memory:"
os.environ["REDIS_URL"] = "redis://localhost:6379"
os.environ["AWS_REGION"] = "us-east-1"


@pytest.fixture
def mock_bedrock_response():
    return {
        "severity_score": 7,
        "root_cause": "Database connection pool exhaustion",
        "recommended_action": "Increase pool size and implement retry logic"
    }


@pytest.fixture
def mock_metric_data():
    return {
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "cpu": {"usage_percent": 45.5},
        "memory": {"total": 16.0, "used": 8.0, "free": 8.0, "percent": 50.0},
        "disk": {"total": 500.0, "used": 200.0, "free": 300.0, "percent": 40.0},
        "network": {"bytes_sent": 1000, "bytes_recv": 2000}
    }


@pytest.fixture
def mock_log_data():
    return {
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "source": "test-service",
        "service": "api",
        "severity": "ERROR",
        "message": "Connection timeout to database",
        "environment": "production",
        "hostname": "test-host"
    }


@pytest.fixture
def mock_alert_rule():
    return {
        "name": "high-cpu-alert",
        "metric": "cpu_usage",
        "condition": "above",
        "threshold": 80.0,
        "duration": 300,
        "severity": "warning",
        "labels": {"env": "production"}
    }