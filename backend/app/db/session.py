from functools import lru_cache

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from ..core.config import Settings, get_settings


@lru_cache
def get_engine(database_url: str | None = None):
    settings = get_settings()
    resolved_url = database_url or settings.database_url
    connect_args = {"check_same_thread": False} if resolved_url.startswith("sqlite") else {}
    return create_engine(resolved_url, connect_args=connect_args)


@lru_cache
def get_session_factory(database_url: str | None = None):
    engine = get_engine(database_url)
    return sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def get_db():
    session_factory = get_session_factory()
    db: Session = session_factory()
    try:
        yield db
    finally:
        db.close()


def create_session(settings: Settings | None = None) -> Session:
    resolved_settings = settings or get_settings()
    session_factory = get_session_factory(resolved_settings.database_url)
    return session_factory()
