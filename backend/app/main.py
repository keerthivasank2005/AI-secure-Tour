from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect, Request
from fastapi.middleware.cors import CORSMiddleware
import logging

from app.core.config import settings
from app.db.session import db
from app.emergency_engine.dispatcher import emergency_hub
from app.routers import (
    auth,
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

app.include_router(auth.router)
app.include_router(safety.router)
app.include_router(security.router)
app.include_router(trust.router)
app.include_router(emergency.router)
app.include_router(companion.router)
app.include_router(group.router)
app.include_router(assistant.router)
app.include_router(debrief.router)
app.include_router(simulation.router)


import os
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

frontend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "frontend"))
if os.path.exists(os.path.join(frontend_dir, "css")):
    app.mount("/css", StaticFiles(directory=os.path.join(frontend_dir, "css")), name="css")
if os.path.exists(os.path.join(frontend_dir, "js")):
    app.mount("/js", StaticFiles(directory=os.path.join(frontend_dir, "js")), name="js")


@app.get("/")
async def root(request: Request):
    accept_header = request.headers.get("accept", "")
    if "text/html" in accept_header and "application/json" not in accept_header:
        index_path = os.path.join(frontend_dir, "index.html")
        if os.path.exists(index_path):
            return FileResponse(index_path)
    return {
        "service": "AI-SecureTour Core Engine",
        "version": settings.VERSION,
        "status": "ONLINE",
        "modules_active": 25,
        "ai_safety_engine": "XGBoost + Isolation Forest + SHAP",
        "cybersecurity_engine": "Honeytoken + Rate Limiting + Threat Scorer",
        "trust_engine": "GPS Plausibility + Device Trust + Multi-Signal Fusion",
        "docs": "/docs",
        "app_ui": "/app"
    }


@app.get("/app", include_in_schema=False)
async def serve_app():
    index_path = os.path.join(frontend_dir, "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return {"error": "Frontend UI not found"}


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
