from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models.research_task_event import ResearchTaskEvent


class EventRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(
        self,
        *,
        task_id: str,
        stage: str | None,
        event_type: str,
        message: str,
    ) -> ResearchTaskEvent:
        event = ResearchTaskEvent(
            task_id=task_id,
            stage=stage,
            event_type=event_type,
            message=message,
        )
        self.db.add(event)
        self.db.commit()
        self.db.refresh(event)
        return event

    def list_by_task_id(self, task_id: str) -> list[ResearchTaskEvent]:
        stmt = (
            select(ResearchTaskEvent)
            .where(ResearchTaskEvent.task_id == task_id)
            .order_by(ResearchTaskEvent.created_at.asc(), ResearchTaskEvent.id.asc())
        )
        return list(self.db.scalars(stmt).all())

    def delete_all(self) -> int:
        count = self.db.query(ResearchTaskEvent).count()
        self.db.query(ResearchTaskEvent).delete()
        self.db.commit()
        return count
