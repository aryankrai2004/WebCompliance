from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field

SearchCategory = Literal[
    "general",
    "website_lookup",
    "scan_history",
    "findings",
    "projects",
    "hipaa_controls",
    "gdpr_controls",
    "alerts",
    "reports",
]


class SearchHistoryCreateRequest(BaseModel):
    query: str = Field(min_length=1, max_length=512)
    category: SearchCategory = "general"
    project_id: Optional[str] = Field(default=None, max_length=64)
    scan_id: Optional[str] = Field(default=None, max_length=64)


class SearchHistoryItemResponse(BaseModel):
    id: str
    user_id: str
    query: str
    category: str
    project_id: Optional[str] = None
    scan_id: Optional[str] = None
    created_at: str


class SearchHistoryListResponse(BaseModel):
    items: list[SearchHistoryItemResponse]
    total: int
    page: int
    page_size: int
    total_pages: int
    retention_days: Optional[int] = None


class SearchHistoryDeleteResult(BaseModel):
    deleted_count: int
    message: str
