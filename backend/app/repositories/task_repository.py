from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models.research_task import ResearchTask


class TaskRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, *, topic: str, time_range: str) -> ResearchTask:
        task = ResearchTask(
            topic=topic,
            time_range=time_range,
            status="pending",
            current_stage=None,
            progress=0,
            error_message=None,
        )
        self.db.add(task)
        self.db.commit()
        self.db.refresh(task)
        return task

    def get(self, task_id: str) -> ResearchTask | None:
        return self.db.get(ResearchTask, task_id)

    def list_recent(
        self,
        *,
        limit: int = 20,
        status: str | None = None,
        keyword: str | None = None,
    ) -> list[ResearchTask]:
        stmt = select(ResearchTask)
        if status and status != "all":
            stmt = stmt.where(ResearchTask.status == status)
        if keyword:
            stmt = stmt.where(ResearchTask.topic.ilike(f"%{keyword}%"))
        stmt = stmt.order_by(ResearchTask.created_at.desc()).limit(limit)
        return list(self.db.scalars(stmt).all())

    def update_status(
        self,
        task: ResearchTask,
        *,
        status: str | None = None,
        current_stage: str | None = None,
        progress: int | None = None,
        error_message: str | None = None,
    ) -> ResearchTask:
        if status is not None:
            task.status = status
        if current_stage is not None:
            task.current_stage = current_stage
        if progress is not None:
            task.progress = progress
        task.error_message = error_message
        self.db.add(task)
        self.db.commit()
        self.db.refresh(task)
        return task

    def delete_all(self) -> int:
        count = self.db.query(ResearchTask).count()
        self.db.query(ResearchTask).delete()
        self.db.commit()
        return count
