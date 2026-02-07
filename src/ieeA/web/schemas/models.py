"""Pydantic models for web API."""

from pydantic import BaseModel
from typing import Optional, Literal, List


class TranslateRequest(BaseModel):
    """Request to start a translation task."""

    arxiv_url: str
    high_quality: bool = False
    model: Optional[str] = None


class TaskStatus(BaseModel):
    """Status of a translation task."""

    task_id: str
    arxiv_id: str
    status: Literal[
        "pending",
        "downloading",
        "parsing",
        "translating",
        "compiling",
        "completed",
        "failed",
    ]
    progress: float = 0.0
    error: Optional[str] = None
    output_path: Optional[str] = None


class CheckExistingResponse(BaseModel):
    """Response for checking if translation already exists."""

    exists: bool
    arxiv_id: str
    pdf_path: Optional[str] = None
    metadata: Optional[dict] = None
