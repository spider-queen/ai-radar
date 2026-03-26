from datetime import datetime
from typing import Dict, List, Literal

from pydantic import BaseModel, Field, HttpUrl


class ResearchRequest(BaseModel):
    topic: str = Field(..., min_length=2, max_length=200, description="Research topic")
    time_range: Literal["24h", "7d", "30d"] = Field(..., description="Research time range")


class SourceItem(BaseModel):
    title: str
    url: HttpUrl
    snippet: str | None = None
    published_at: str | None = None
    source: str | None = None


class PlannerOutput(BaseModel):
    queries: List[str] = Field(min_length=3, max_length=5)


class AnalystOutput(BaseModel):
    title: str
    summary: str
    key_points: List[str]
    categorized_insights: Dict[str, List[str]] = Field(default_factory=dict)


class ResearchResponse(BaseModel):
    title: str
    summary: str
    key_points: List[str]
    markdown_report: str
    sources: List[SourceItem]
    categorized_insights: Dict[str, List[str]] = Field(default_factory=dict)


class TaskCreateResponse(BaseModel):
    task_id: str
    status: str


class TaskStatusResponse(BaseModel):
    task_id: str
    topic: str
    time_range: str
    status: str
    current_stage: str | None = None
    progress: int
    error_message: str | None = None
    report_available: bool = False
    created_at: datetime
    updated_at: datetime


class TaskListItem(BaseModel):
    task_id: str
    topic: str
    status: str
    current_stage: str | None = None
    progress: int
    created_at: datetime


class TaskReportResponse(ResearchResponse):
    task_id: str


class TaskEventResponse(BaseModel):
    id: int
    task_id: str
    stage: str | None = None
    event_type: str
    message: str
    created_at: datetime
