"""History API router for managing translation task history."""

from dataclasses import asdict
from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from ..services.history_service import HistoryService, TaskSummary, TaskDetail

router = APIRouter(prefix="/api/history", tags=["history"])

OUTPUT_DIR = Path("output")


class TaskSummaryResponse(BaseModel):
    arxiv_id: str
    title: Optional[str]
    authors: Optional[List[str]]
    date: str
    hq_mode: bool
    pdf_exists: bool
    output_path: str


class TaskDetailResponse(TaskSummaryResponse):
    abstract: Optional[str]
    arxiv_url: Optional[str]
    source_file: Optional[str]
    timing: Optional[dict]
    chunk_count: int
    batch_count: int
    skipped_count: int


class DeleteResponse(BaseModel):
    success: bool
    message: str


def get_history_service() -> HistoryService:
    return HistoryService(OUTPUT_DIR)


@router.get("", response_model=List[TaskSummaryResponse])
async def list_history():
    """List all translation tasks."""
    service = get_history_service()
    tasks = service.scan_history()
    return [asdict(task) for task in tasks]


@router.get("/{arxiv_id}", response_model=TaskDetailResponse)
async def get_task(arxiv_id: str):
    """Get detailed information about a specific translation task."""
    service = get_history_service()
    task = service.get_task_detail(arxiv_id)
    if task is None:
        raise HTTPException(status_code=404, detail=f"Task '{arxiv_id}' not found")
    return asdict(task)


@router.delete("/{arxiv_id}", response_model=DeleteResponse)
async def delete_task(arxiv_id: str):
    """Delete a translation task and its directory."""
    service = get_history_service()
    success = service.delete_task(arxiv_id)
    if not success:
        raise HTTPException(status_code=404, detail=f"Task '{arxiv_id}' not found")
    return DeleteResponse(
        success=True, message=f"Task '{arxiv_id}' deleted successfully"
    )
