import asyncio
import json
import logging
import os
import smtplib
from dataclasses import dataclass
from datetime import datetime
from email.mime.text import MIMEText

import aiohttp
import redis.asyncio as redis
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from api.models import database
from api.models.schemas import AlertResponse

logger = logging.getLogger(__name__)


@dataclass
class AlertNotification:
    rule_name: str
    severity: str
    message: str
    labels: dict
    fired_at: datetime


class AlertingService:
    def __init__(self):
        self.slack_webhook = None
        self.smtp_host = None
        self.smtp_port = None
        self.smtp_user = None
        self.smtp_password = None
        self.smtp_from = None
        self.pagerduty_webhook = None
        self.redis_client: redis.Redis | None = None

    def init(
        self,
        slack_webhook: str | None = None,
        smtp_host: str | None = None,
        smtp_port: int = 587,
        smtp_user: str | None = None,
        smtp_password: str | None = None,
        smtp_from: str | None = None,
        pagerduty_webhook: str | None = None,
    ) -> None:
        self.slack_webhook = slack_webhook or os.getenv("SLACK_WEBHOOK_URL")
        self.smtp_host = smtp_host or os.getenv("SMTP_HOST")
        self.smtp_port = smtp_port
        self.smtp_user = smtp_user or os.getenv("SMTP_USER")
        self.smtp_password = smtp_password or os.getenv("SMTP_PASSWORD")
        self.smtp_from = smtp_from or os.getenv("SMTP_FROM", "alerts@observeiq.local")
        self.pagerduty_webhook = pagerduty_webhook or os.getenv("PAGERDUTY_WEBHOOK_URL")
        logger.info("Alerting service initialized")

    async def send_slack_alert(self, notification: AlertNotification) -> bool:
        if not self.slack_webhook:
            logger.debug("Slack webhook not configured")
            return False

        try:
            color = {
                "critical": "#FF0000",
                "error": "#FF4400",
                "warning": "#FFA500",
                "info": "#008000",
            }.get(notification.severity.lower(), "#008000")

            payload = {
                "attachments": [
                    {
                        "color": color,
                        "title": f"Alert: {notification.rule_name}",
                        "text": notification.message,
                        "fields": [
                            {
                                "title": "Severity",
                                "value": notification.severity,
                                "short": True,
                            },
                            {"title": "Status", "value": "Firing", "short": True},
                        ],
                        "footer": "ObserveIQ",
                        "ts": int(notification.fired_at.timestamp()),
                    }
                ]
            }

            async with (
                aiohttp.ClientSession() as session,
                session.post(self.slack_webhook, json=payload) as resp,
            ):
                if resp.status == 200:
                    logger.info(f"Slack alert sent for {notification.rule_name}")
                    return True
                else:
                    logger.error(f"Slack alert failed: {resp.status}")
                    return False
        except Exception as e:
            logger.error(f"Failed to send Slack alert: {e}")
            return False

    async def send_email_alert(
        self, notification: AlertNotification, recipients: list[str]
    ) -> bool:
        if not self.smtp_host or not self.smtp_user:
            logger.debug("SMTP not configured")
            return False

        try:
            msg = MIMEText(
                f"""
Alert: {notification.rule_name}

Severity: {notification.severity}
Time: {notification.fired_at.isoformat()}

Message:
{notification.message}

Labels:
{json.dumps(notification.labels, indent=2)}
""",
                "plain",
                "utf-8",
            )

            msg["Subject"] = (
                f"[{notification.severity.upper()}] ObserveIQ Alert: {notification.rule_name}"
            )
            msg["From"] = self.smtp_from
            msg["To"] = ", ".join(recipients)

            with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
                server.starttls()
                server.login(self.smtp_user, self.smtp_password)
                server.send_message(msg)

            logger.info(f"Email alert sent for {notification.rule_name}")
            return True
        except Exception as e:
            logger.error(f"Failed to send email alert: {e}")
            return False

    async def send_pagerduty_alert(self, notification: AlertNotification) -> bool:
        if not self.pagerduty_webhook:
            logger.debug("PagerDuty webhook not configured")
            return False

        try:
            payload = {
                "routing_key": self.pagerduty_webhook.split("/")[-1],
                "event_action": "trigger",
                "payload": {
                    "summary": f"{notification.rule_name}: {notification.message}",
                    "severity": notification.severity.lower(),
                    "source": "observeiq",
                    "timestamp": notification.fired_at.isoformat(),
                },
            }

            async with (
                aiohttp.ClientSession() as session,
                session.post(
                    "https://events.pagerduty.com/v2/enqueue", json=payload
                ) as resp,
            ):
                if resp.status == 202:
                    logger.info(f"PagerDuty alert sent for {notification.rule_name}")
                    return True
                else:
                    logger.error(f"PagerDuty alert failed: {resp.status}")
                    return False
        except Exception as e:
            logger.error(f"Failed to send PagerDuty alert: {e}")
            return False

    async def send_alert_notifications(
        self, notification: AlertNotification, channels: list[str] | None = None
    ) -> None:
        channels = channels or ["slack"]

        tasks = []
        if "slack" in channels:
            tasks.append(self.send_slack_alert(notification))
        if "email" in channels:
            tasks.append(self.send_email_alert(notification, ["oncall@example.com"]))
        if "pagerduty" in channels:
            tasks.append(self.send_pagerduty_alert(notification))

        results = await asyncio.gather(*tasks, return_exceptions=True)
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                logger.error(f"Notification channel {channels[i]} failed: {result}")


alerting_service = AlertingService()


async def init_alerting() -> None:
    alerting_service.init()


async def send_alert_notifications(
    rule_name: str,
    severity: str,
    message: str,
    labels: dict,
    fired_at: datetime,
    channels: list[str] | None = None,
) -> None:
    notification = AlertNotification(
        rule_name=rule_name,
        severity=severity,
        message=message,
        labels=labels,
        fired_at=fired_at,
    )
    await alerting_service.send_alert_notifications(notification, channels)


async def evaluate_alert_rule(
    session: AsyncSession, rule: database.AlertRule, metric: dict
) -> AlertResponse | None:
    metric_value = metric.get(rule.metric)
    if metric_value is None:
        return None

    condition_met = False
    if (
        rule.condition == "above"
        and metric_value > rule.threshold
        or rule.condition == "below"
        and metric_value < rule.threshold
    ):
        condition_met = True

    if not condition_met:
        return None

    existing_firing = await session.execute(
        select(database.Alert).where(
            database.Alert.rule_id == rule.id, database.Alert.status == "firing"
        )
    )
    if existing_firing.scalar_one_or_none():
        return None

    alert = database.Alert(
        rule_id=rule.id,
        rule_name=rule.name,
        severity=rule.severity,
        status="firing",
        message=f"{rule.name}: {rule.metric} {rule.condition} {rule.threshold}",
        labels=rule.labels,
        fired_at=datetime.utcnow(),
    )
    session.add(alert)
    await session.commit()
    await session.refresh(alert)

    await send_alert_notifications(
        rule.name, rule.severity, alert.message, rule.labels or {}, alert.fired_at
    )

    return AlertResponse(
        id=alert.id,
        rule_id=alert.rule_id,
        rule_name=alert.rule_name,
        severity=alert.severity,
        status=alert.status,
        message=alert.message,
        labels=alert.labels,
        fired_at=alert.fired_at,
        resolved_at=alert.resolved_at,
    )


async def resolve_alert(session: AsyncSession, alert_id: int) -> bool:
    alert = await session.get(database.Alert, alert_id)
    if not alert or alert.status != "firing":
        return False

    alert.status = "resolved"
    alert.resolved_at = datetime.utcnow()
    await session.commit()
    return True
