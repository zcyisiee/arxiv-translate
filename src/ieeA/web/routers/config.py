"""Configuration API router for config, glossary, and examples management."""

from typing import Any, Dict

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from ieeA.web.services.config_service import get_config_service

router = APIRouter(prefix="/api", tags=["config"])


class ConfigResponse(BaseModel):
    config: Dict[str, Any]


class ConfigUpdateRequest(BaseModel):
    config: Dict[str, Any]


class GlossaryResponse(BaseModel):
    glossary: Dict[str, Any]


class GlossaryUpdateRequest(BaseModel):
    glossary: Dict[str, Any]


class ExamplesResponse(BaseModel):
    examples: Dict[str, Any]


class ExamplesUpdateRequest(BaseModel):
    examples: Dict[str, Any]


class ValidationResponse(BaseModel):
    valid: bool
    errors: list[str]


# ========== Config ==========


@router.get("/config", response_model=ConfigResponse)
def get_config():
    service = get_config_service()
    return ConfigResponse(config=service.get_config())


@router.put("/config", response_model=ConfigResponse)
def update_config(request: ConfigUpdateRequest):
    service = get_config_service()
    success, errors = service.update_config(request.config)
    if not success:
        raise HTTPException(status_code=400, detail={"errors": errors})
    return ConfigResponse(config=service.get_config())


@router.post("/config/validate", response_model=ValidationResponse)
def validate_config(request: ConfigUpdateRequest):
    service = get_config_service()
    valid, errors = service.validate_config(request.config)
    return ValidationResponse(valid=valid, errors=errors)


# ========== Glossary ==========


@router.get("/glossary", response_model=GlossaryResponse)
def get_glossary():
    service = get_config_service()
    return GlossaryResponse(glossary=service.get_glossary())


@router.put("/glossary", response_model=GlossaryResponse)
def update_glossary(request: GlossaryUpdateRequest):
    service = get_config_service()
    success, errors = service.update_glossary(request.glossary)
    if not success:
        raise HTTPException(status_code=400, detail={"errors": errors})
    return GlossaryResponse(glossary=service.get_glossary())


# ========== Examples ==========


@router.get("/examples", response_model=ExamplesResponse)
def get_examples():
    service = get_config_service()
    return ExamplesResponse(examples=service.get_examples())


@router.put("/examples", response_model=ExamplesResponse)
def update_examples(request: ExamplesUpdateRequest):
    service = get_config_service()
    success, errors = service.update_examples(request.examples)
    if not success:
        raise HTTPException(status_code=400, detail={"errors": errors})
    return ExamplesResponse(examples=service.get_examples())
