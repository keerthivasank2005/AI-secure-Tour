from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect, Request
from fastapi.middleware.cors import CORSMiddleware
import logging

from app.core.config import settings
from app.core.logging_utils import PIIScrubbingFilter
from app.db.session import db
from app.emergency_engine.dispatcher import emergency_hub
from app.routers import (
    agent,
    auth,
    companion_links,
    features,
    location,
    safety,
    security,
    trust,
    emergency,
    companion,
    group,
    assistant,
    debrief,
    simulation
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("ai_securetour")
logging.getLogger().addFilter(PIIScrubbingFilter())

app = FastAPI(
    title=settings.PROJECT_NAME,
    description="AI + Cybersecurity Based Smart Tourist Safety & Intelligent Emergency Response System",
    version=settings.VERSION,
    docs_url="/docs",
    redoc_url="/redoc"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Idempotency-Key"],
)

app.include_router(agent.router)
app.include_router(auth.router)
app.include_router(companion_links.router)
app.include_router(features.router)
app.include_router(location.router)
app.include_router(safety.router)
app.include_router(security.router)
app.include_router(trust.router)
app.include_router(emergency.router)
app.include_router(companion.router)
app.include_router(group.router)
app.include_router(assistant.router)
app.include_router(debrief.router)
app.include_router(simulation.router)


@app.get("/")
async def root():
    return {
        "service": "AI-SecureTour Core Engine",
        "version": settings.VERSION,
        "status": "ONLINE",
        "modules_active": 25,
        "ai_safety_engine": "Rule Baseline + Optional Shadow ML (XGBoost / Isolation Forest / SHAP)",
        "cybersecurity_engine": "Honeytoken + Rate Limiting + Threat Scorer",
        "trust_engine": "GPS Signal Check (Unverified Flags) + Device Trust + Emergency Trust",
        "docs": "/docs",
    }


@app.get("/health")
async def health():
    try:
        storage = db.check_connection()
    except Exception as exc:
        logger.exception("Backend storage health check failed.")
        raise HTTPException(
            status_code=503,
            detail="Backend storage is unavailable or not initialized.",
        ) from exc

    return {"status": "healthy", "storage": storage, "engines": "operational"}


@app.websocket("/ws/realtime")
async def websocket_realtime_endpoint(websocket: WebSocket):
    await emergency_hub.connect(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            await websocket.send_json({"type": "PONG", "received": data})
    except WebSocketDisconnect:
        emergency_hub.disconnect(websocket)
    except Exception as e:
        emergency_hub.disconnect(websocket)
