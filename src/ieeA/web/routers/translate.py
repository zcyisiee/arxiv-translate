"""Translation API router."""

from fastapi import APIRouter, HTTPException, Query
from pathlib import Path

from ieeA.web.schemas.models import TranslateRequest, TaskStatus, CheckExistingResponse
from ieeA.web.services.translate_service import TranslateService

router = APIRouter(prefix="/api/translate", tags=["translate"])

_service: TranslateService | None = None


def get_service() -> TranslateService:
    global _service
    if _service is None:
        _service = TranslateService(output_dir=Path("output"))
    return _service


@router.get("/check", response_model=CheckExistingResponse)
async def check_existing(arxiv_url: str = Query(..., description="arXiv URL or ID")):
    service = get_service()
    result = service.check_existing(arxiv_url)
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return CheckExistingResponse(
        exists=result["exists"],
        arxiv_id=result["arxiv_id"],
        pdf_path=result.get("pdf_path"),
        metadata=result.get("metadata"),
    )


@router.post("", response_model=TaskStatus)
async def start_translation(request: TranslateRequest):
    service = get_service()
    result = service.start_translation(
        arxiv_url=request.arxiv_url,
        high_quality=request.high_quality,
        model=request.model,
    )
    if "error" in result:
        raise HTTPException(status_code=409, detail=result)
    return TaskStatus(
        task_id=result["task_id"],
        arxiv_id=result["arxiv_id"],
        status=result["status"],
    )


@router.get("/{task_id}", response_model=TaskStatus)
async def get_task_status(task_id: str):
    service = get_service()
    result = service.get_task_status(task_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return TaskStatus(
        task_id=result["task_id"],
        arxiv_id=result["arxiv_id"],
        status=result["status"],
        progress=result["progress"],
        error=result.get("error"),
        output_path=result.get("output_path"),
    )
