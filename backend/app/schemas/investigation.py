"""Pydantic schemas for investigations and uploaded evidence records."""

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, field_validator


class InvestigationCreate(BaseModel):
    """Request payload for creating a new investigation workspace."""

    title: str = Field(..., min_length=3, max_length=140)
    description: str = Field(default="", max_length=2000)

    @field_validator("title")
    @classmethod
    def strip_title(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 3:
            raise ValueError("Investigation title must be at least 3 characters.")
        return cleaned

    @field_validator("description")
    @classmethod
    def strip_description(cls, value: str) -> str:
        return value.strip()


class EvidenceItemResponse(BaseModel):
    """Public metadata view for an uploaded evidence document (excludes private storage path)."""

    id: str
    investigation_id: str
    original_filename: str
    file_type: str
    mime_type: str
    file_size: int
    sha256: str
    extracted_text: Optional[str] = None
    extraction_method: Optional[str] = None
    extraction_status: str = "pending"
    extraction_error: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime


class EvidenceUploadError(BaseModel):
    """Per-file validation or storage error during batch upload."""

    filename: str
    detail: str


class EvidenceUploadResponse(BaseModel):
    """Result of uploading one or more evidence files."""

    uploaded: List[EvidenceItemResponse] = Field(default_factory=list)
    errors: List[EvidenceUploadError] = Field(default_factory=list)


class DeleteResponse(BaseModel):
    """Result of a deletion operation."""

    deleted: bool
    id: str
    detail: str
