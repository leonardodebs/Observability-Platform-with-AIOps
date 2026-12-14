import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from api.routers import alerts, health, insights, logs, metrics
from api.services import alerting, bedrock
from api.services.database import close_db, init_db
from api.services.redis import close_redis, init_redis

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting ObserveIQ API...")

    await init_db()
    await init_redis()

    bedrock.init_bedrock(
        region=os.getenv("AWS_REGION", "us-east-1"),
        model_id=os.getenv(
            "BEDROCK_MODEL_ID", "anthropic.claude-3-haiku-20240307-v1-0"
        ),
        aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID"),
        aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY"),
    )
    await alerting.init_alerting()

    logger.info("ObserveIQ API started successfully")

    yield

    logger.info("Shutting down ObserveIQ API...")
    await close_redis()
    await close_db()
    logger.info("ObserveIQ API shut down complete")


app = FastAPI(
    title="ObserveIQ API",
    description="Intelligent Observability Platform API",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router, prefix="/api/v1", tags=["health"])
app.include_router(metrics.router, prefix="/api/v1", tags=["metrics"])
app.include_router(logs.router, prefix="/api/v1", tags=["logs"])
app.include_router(alerts.router, prefix="/api/v1", tags=["alerts"])
app.include_router(insights.router, prefix="/api/v1", tags=["insights"])


class ConnectionManager:
    def __init__(self):
        self.active_connections: list[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def broadcast(self, message: dict):
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except Exception:
                logger.debug("Falha ao enviar mensagem pelo WebSocket", exc_info=True)


manager = ConnectionManager()


@app.websocket("/ws/metrics")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        manager.disconnect(websocket)


@app.get("/")
async def root():
    return {"message": "ObserveIQ API", "version": "1.0.0"}
