from fastapi import APIRouter, BackgroundTasks, Depends, Query
from sqlalchemy.orm import Session

from ..core.config import Settings, get_settings
from ..db.session import get_db
from ..schemas.research import (
    ResearchRequest,
    TaskCreateResponse,
    TaskEventResponse,
    TaskListItem,
    TaskReportResponse,
    TaskStatusResponse,
)
from ..services.llm import get_llm_service
from ..services.research_service import ResearchService
from ..services.search import get_search_service
from ..services.task_service import TaskService

router = APIRouter(prefix="/research", tags=["research"])


def get_task_service(
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> TaskService:
    search_service = get_search_service(settings)
    llm_service = get_llm_service(settings)
    research_service = ResearchService(search_service=search_service, llm_service=llm_service)
    return TaskService(db=db, settings=settings, research_service=research_service)


@router.post("/tasks", response_model=TaskCreateResponse, status_code=202)
def create_task(
    payload: ResearchRequest,
    background_tasks: BackgroundTasks,
    task_service: TaskService = Depends(get_task_service),
) -> TaskCreateResponse:
    task = task_service.create_task(payload)
    background_tasks.add_task(task_service.run_task, task.task_id)
    return task


@router.get("/tasks", response_model=list[TaskListItem])
def list_tasks(
    status: str | None = Query(default=None),
    keyword: str | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    task_service: TaskService = Depends(get_task_service),
) -> list[TaskListItem]:
    return task_service.list_tasks_filtered(status=status, keyword=keyword, limit=limit)


@router.delete("/tasks")
def clear_tasks(task_service: TaskService = Depends(get_task_service)) -> dict:
    return task_service.clear_all_tasks()


@router.get("/tasks/{task_id}", response_model=TaskStatusResponse)
def get_task(task_id: str, task_service: TaskService = Depends(get_task_service)) -> TaskStatusResponse:
    return task_service.get_task_status(task_id)


@router.get("/tasks/{task_id}/report", response_model=TaskReportResponse)
def get_report(
    task_id: str,
    task_service: TaskService = Depends(get_task_service),
) -> TaskReportResponse:
    return task_service.get_report(task_id)


@router.get("/tasks/{task_id}/events", response_model=list[TaskEventResponse])
def get_events(
    task_id: str,
    task_service: TaskService = Depends(get_task_service),
) -> list[TaskEventResponse]:
    return task_service.list_events(task_id)
