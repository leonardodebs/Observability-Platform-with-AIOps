import os
import sys
import time
import json
import logging
import threading
from datetime import datetime
from typing import Any, Optional

import yaml
import requests
import psutil

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class MetricsCollector:
    def __init__(self, config_path: str = "config.yaml"):
        self.config_path = config_path
        self.config: dict[str, Any] = {}
        self.running = False
        self._lock = threading.Lock()

    def load_config(self) -> None:
        with open(self.config_path, 'r') as f:
            self.config = yaml.safe_load(f)
        logger.info(f"Loaded config from {self.config_path}")

    def collect_cpu(self) -> float:
        return psutil.cpu_percent(interval=1)

    def collect_memory(self) -> dict[str, float]:
        mem = psutil.virtual_memory()
        return {
            "total": mem.total / (1024**3),
            "used": mem.used / (1024**3),
            "free": mem.free / (1024**3),
            "percent": mem.percent
        }

    def collect_disk(self) -> dict[str, Any]:
        disk = psutil.disk_usage('/')
        return {
            "total": disk.total / (1024**3),
            "used": disk.used / (1024**3),
            "free": disk.free / (1024**3),
            "percent": disk.percent
        }

    def collect_network(self) -> dict[str, Any]:
        net = psutil.net_io_counters()
        return {
            "bytes_sent": net.bytes_sent,
            "bytes_recv": net.bytes_recv,
            "packets_sent": net.packets_sent,
            "packets_recv": net.packets_recv,
            "errin": net.errin,
            "errout": net.errout,
            "dropin": net.dropin,
            "dropout": net.dropout
        }

    def collect_all(self) -> dict[str, Any]:
        return {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "cpu": {
                "usage_percent": self.collect_cpu()
            },
            "memory": self.collect_memory(),
            "disk": self.collect_disk(),
            "network": self.collect_network()
        }

    def send_metrics(self, metrics: dict[str, Any], target: dict[str, Any]) -> bool:
        payload = {
            "metrics": metrics,
            "labels": target.get("labels", {}),
            "source": target.get("name", "unknown")
        }
        endpoint = target.get("endpoint")
        if not endpoint:
            logger.error(f"No endpoint configured for {target.get('name')}")
            return False

        max_attempts = self.config.get("retry", {}).get("max_attempts", 3)
        backoff = self.config.get("retry", {}).get("backoff_seconds", 5)

        for attempt in range(max_attempts):
            try:
                response = requests.post(
                    endpoint,
                    json=payload,
                    timeout=10
                )
                if response.status_code in (200, 201):
                    logger.info(f"Metrics sent successfully to {target.get('name')}")
                    return True
                else:
                    logger.warning(
                        f"Failed to send metrics: {response.status_code}"
                    )
            except requests.RequestException as e:
                logger.warning(f"Attempt {attempt + 1} failed: {e}")
                if attempt < max_attempts - 1:
                    time.sleep(backoff * (attempt + 1))

        logger.error(f"All attempts failed for {target.get('name')}")
        return False

    def collect_loop(self) -> None:
        interval = self.config.get("interval", 30)
        targets = self.config.get("targets", [])
        batch_size = self.config.get("batch_size", 10)

        while self.running:
            metrics = self.collect_all()

            with self._lock:
                for target in targets:
                    self.send_metrics(metrics, target)

            time.sleep(interval)

    def start(self) -> None:
        self.load_config()
        self.running = True

        collector_thread = threading.Thread(target=self.collect_loop, daemon=True)
        collector_thread.start()

        logger.info("Metrics collector started")

    def stop(self) -> None:
        self.running = False
        logger.info("Metrics collector stopped")


def main():
    config_path = os.environ.get("CONFIG_FILE", "config.yaml")

    collector = MetricsCollector(config_path)
    collector.start()

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        collector.stop()


if __name__ == "__main__":
    main()