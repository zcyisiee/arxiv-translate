"""FastAPI application for ieeA Web API."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from ieeA.web.routers import config, history, translate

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
