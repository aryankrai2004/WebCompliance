from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class ProjectScopeInput(BaseModel):
    authorization_confirmed: bool = False
    authorized_domains: list[str] = Field(default_factory=list)
    approved_third_party_domains: list[str] = Field(default_factory=list)
    allowed_paths: list[str] = Field(default_factory=list)
    excluded_paths: list[str] = Field(default_factory=list)
    max_pages: int = Field(default=150, ge=1, le=2000)
    max_depth: int = Field(default=4, ge=1, le=10)
    request_timeout_ms: int = Field(default=8000, ge=1000, le=60000)


class ProjectCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    description: str = Field(default="", max_length=2000)
    target_url: str = Field(min_length=8, max_length=1024)
    scope: ProjectScopeInput = Field(default_factory=ProjectScopeInput)


class ProjectUpdateRequest(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=200)
    description: Optional[str] = Field(default=None, max_length=2000)
    target_url: Optional[str] = Field(default=None, min_length=8, max_length=1024)
    scope: Optional[ProjectScopeInput] = None


class ProjectResponse(BaseModel):
    id: str
    name: str
    description: str
    target_url: str
    domain: str
    scope: ProjectScopeInput
    scan_count: int = 0
    created_at: datetime
    updated_at: datetime
