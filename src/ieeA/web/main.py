"""FastAPI application for ieeA Web API."""

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from ieeA.web.routers import config, history, translate
from ieeA.web.websocket.manager import manager

app = FastAPI(
    title="ieeA Web API",
    description="Web API for arXiv paper translation management",
    version="1.0.0",
)

# Configure CORS for frontend access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(config.router)
app.include_router(history.router)
app.include_router(translate.router)


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "ok"}


@app.websocket("/ws/translate/{task_id}")
async def websocket_translate(websocket: WebSocket, task_id: str):
    """
    WebSocket endpoint for real-time translation output.

    Clients connect to receive live updates during translation:
    - output: Single line of stdout
    - progress: Stage changes and percentage
    - error: Error notifications
    - complete: Translation finished

    Supports reconnection - new connections receive buffered messages (last 100 lines).
    """
    await manager.connect(websocket, task_id)
    try:
        # Keep connection alive and handle client messages
        while True:
            # Wait for any message from client (ping/pong or close)
            # This keeps the connection alive
            data = await websocket.receive_text()
            # Client can send "ping" to keep alive
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        await manager.disconnect(websocket, task_id)
