from __future__ import annotations

import json
import logging

from sqlalchemy.orm import Session

from ..core.config import Settings
from ..core.exceptions import AppError
from ..db.session import create_session
from ..repositories.report_repository import ReportRepository
from ..repositories.task_repository import TaskRepository
from ..schemas.research import (
    ResearchRequest,
    TaskCreateResponse,
    TaskEventResponse,
    TaskListItem,
    TaskReportResponse,
    TaskStatusResponse,
)
from .event_service import EventService
from .research_service import ResearchService

logger = logging.getLogger(__name__)


class TaskService:
    def __init__(self, db: Session, settings: Settings, research_service: ResearchService) -> None:
        self.db = db
        self.settings = settings
        self.research_service = research_service
        self.task_repo = TaskRepository(db)
        self.report_repo = ReportRepository(db)
        self.event_service = EventService(db)

    def create_task(self, payload: ResearchRequest) -> TaskCreateResponse:
        task = self.task_repo.create(topic=payload.topic, time_range=payload.time_range)
        self.event_service.create_event(
            task_id=task.id,
            stage=None,
            event_type="info",
            message="Task created and queued for execution.",
        )
        logger.info("task created | task_id=%s", task.id)
        return TaskCreateResponse(task_id=task.id, status=task.status)

    def run_task(self, task_id: str) -> None:
        db = create_session(self.settings)
        task_repo = TaskRepository(db)
        report_repo = ReportRepository(db)
        event_service = EventService(db)
        try:
            task = task_repo.get(task_id)
            if task is None:
                logger.error("task not found for background execution | task_id=%s", task_id)
                return

            task_repo.update_status(task, status="running", current_stage="planner", progress=0)
            event_service.create_event(
                task_id=task_id,
                stage=None,
                event_type="started",
                message="Task execution started.",
            )
            logger.info("task started | task_id=%s", task_id)
            report = self.research_service.run_for_task(
                topic=task.topic,
                time_range=task.time_range,
                progress_callback=lambda stage, progress: self._update_progress(
                    task_id=task_id, stage=stage, progress=progress
                ),
                event_callback=lambda stage, event_type, message: self._create_event(
                    task_id=task_id,
                    stage=stage,
                    event_type=event_type,
                    message=message,
                ),
            )
            report_repo.upsert(task_id=task_id, report=report)

            task = task_repo.get(task_id)
            if task is not None:
                task_repo.update_status(task, status="completed", current_stage="writer", progress=100)
            event_service.create_event(
                task_id=task_id,
                stage="writer",
                event_type="finished",
                message="Task completed successfully.",
            )
            logger.info("task completed | task_id=%s", task_id)
        except Exception as exc:
            logger.exception("task failed | task_id=%s", task_id)
            task = task_repo.get(task_id)
            if task is not None:
                task_repo.update_status(
                    task,
                    status="failed",
                    progress=task.progress,
                    current_stage=task.current_stage,
                    error_message=str(exc),
                )
            event_service.create_event(
                task_id=task_id,
                stage=task.current_stage if task is not None else None,
                event_type="failed",
                message=str(exc),
            )
        finally:
            db.close()

    def _update_progress(self, *, task_id: str, stage: str, progress: int) -> None:
        db = create_session(self.settings)
        try:
            repo = TaskRepository(db)
            task = repo.get(task_id)
            if task is None:
                return
            repo.update_status(task, status="running", current_stage=stage, progress=progress)
            logger.info(
                "task progress updated | task_id=%s | stage=%s | progress=%s",
                task_id,
                stage,
                progress,
            )
        finally:
            db.close()

    def get_task_status(self, task_id: str) -> TaskStatusResponse:
        task = self.task_repo.get(task_id)
        if task is None:
            raise AppError(
                "Task not found.",
                status_code=404,
                error_code="task_not_found",
                details={"task_id": task_id},
            )
        return TaskStatusResponse(
            task_id=task.id,
            topic=task.topic,
            time_range=task.time_range,
            status=task.status,
            current_stage=task.current_stage,
            progress=task.progress,
            error_message=task.error_message,
            report_available=self.report_repo.get_by_task_id(task_id) is not None,
            created_at=task.created_at,
            updated_at=task.updated_at,
        )

    def list_tasks_filtered(
        self,
        *,
        status: str | None = None,
        keyword: str | None = None,
        limit: int = 20,
    ) -> list[TaskListItem]:
        tasks = self.task_repo.list_recent(limit=limit, status=status, keyword=keyword)
        return [
            TaskListItem(
                task_id=task.id,
                topic=task.topic,
                status=task.status,
                current_stage=task.current_stage,
                progress=task.progress,
                created_at=task.created_at,
            )
            for task in tasks
        ]

    def get_report(self, task_id: str) -> TaskReportResponse:
        task = self.task_repo.get(task_id)
        if task is None:
            raise AppError(
                "Task not found.",
                status_code=404,
                error_code="task_not_found",
                details={"task_id": task_id},
            )
        report = self.report_repo.get_by_task_id(task_id)
        if report is None:
            raise AppError(
                "Report not available yet.",
                status_code=404,
                error_code="report_not_found",
                details={"task_id": task_id, "status": task.status},
            )

        return TaskReportResponse(
            task_id=task_id,
            title=report.title,
            summary=report.summary,
            key_points=json.loads(report.key_points_json),
            markdown_report=report.markdown_report,
            sources=json.loads(report.sources_json),
            categorized_insights=json.loads(report.categorized_insights_json),
        )

    def list_events(self, task_id: str) -> list[TaskEventResponse]:
        task = self.task_repo.get(task_id)
        if task is None:
            raise AppError(
                "Task not found.",
                status_code=404,
                error_code="task_not_found",
                details={"task_id": task_id},
            )
        return self.event_service.list_events(task_id)

    def clear_all_tasks(self) -> dict:
        deleted_events = EventService(self.db).repo.delete_all()
        deleted_reports = self.report_repo.delete_all()
        deleted_tasks = self.task_repo.delete_all()
        logger.info(
            "history cleared | tasks=%s | reports=%s | events=%s",
            deleted_tasks,
            deleted_reports,
            deleted_events,
        )
        return {
            "deleted_tasks": deleted_tasks,
            "deleted_reports": deleted_reports,
            "deleted_events": deleted_events,
        }

    def _create_event(
        self,
        *,
        task_id: str,
        stage: str | None,
        event_type: str,
        message: str,
    ) -> None:
        db = create_session(self.settings)
        try:
            EventService(db).create_event(
                task_id=task_id,
                stage=stage,
                event_type=event_type,
                message=message,
            )
            logger.info(
                "task event created | task_id=%s | stage=%s | type=%s",
                task_id,
                stage,
                event_type,
            )
        finally:
            db.close()
