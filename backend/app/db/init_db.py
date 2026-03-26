from .base import Base
from .session import get_engine
from ..models import research_report, research_task, research_task_event  # noqa: F401


def init_db() -> None:
    engine = get_engine()
    Base.metadata.create_all(bind=engine)
