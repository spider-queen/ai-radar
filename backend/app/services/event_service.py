from __future__ import annotations

from sqlalchemy.orm import Session

from ..repositories.event_repository import EventRepository
from ..schemas.research import TaskEventResponse


class EventService:
    def __init__(self, db: Session) -> None:
        self.repo = EventRepository(db)

    def create_event(
        self,
        *,
        task_id: str,
        stage: str | None,
        event_type: str,
        message: str,
    ) -> TaskEventResponse:
        event = self.repo.create(
            task_id=task_id,
            stage=stage,
            event_type=event_type,
            message=message,
        )
        return TaskEventResponse(
            id=event.id,
            task_id=event.task_id,
            stage=event.stage,
            event_type=event.event_type,
            message=event.message,
            created_at=event.created_at,
        )

    def list_events(self, task_id: str) -> list[TaskEventResponse]:
        events = self.repo.list_by_task_id(task_id)
        return [
            TaskEventResponse(
                id=event.id,
                task_id=event.task_id,
                stage=event.stage,
                event_type=event.event_type,
                message=event.message,
                created_at=event.created_at,
            )
            for event in events
        ]
