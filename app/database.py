"""SQLAlchemy database engine and session management."""

from collections.abc import Generator
from functools import lru_cache
from pathlib import Path

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import get_settings


def _ensure_models_imported() -> None:
    """Import ORM models so Base.metadata includes the mapped tables."""
    from app import models  # noqa: F401


class Base(DeclarativeBase):
    """Declarative base for ORM models."""


@lru_cache
def get_engine() -> Engine:
    """Create and cache the SQLAlchemy engine."""
    settings = get_settings()
    connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
    return create_engine(settings.database_url, connect_args=connect_args)


@lru_cache
def get_session_factory() -> sessionmaker[Session]:
    """Create and cache the session factory."""
    return sessionmaker(autocommit=False, autoflush=False, bind=get_engine())


def get_db() -> Generator[Session, None, None]:
    """Yield a database session for request-scoped dependency injection."""
    db = get_session_factory()()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Create all database tables if they do not exist."""
    _ensure_models_imported()

    settings = get_settings()
    if settings.database_url.startswith("sqlite:///"):
        db_path = settings.database_url.removeprefix("sqlite:///")
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    engine = get_engine()
    Base.metadata.create_all(bind=engine)
    _ensure_call_columns(engine)


def _ensure_call_columns(engine: Engine) -> None:
    """Add new columns to existing SQLite calls tables when missing."""
    inspector = inspect(engine)
    if "calls" not in inspector.get_table_names():
        return

    existing_columns = {column["name"] for column in inspector.get_columns("calls")}
    migrations = {
        "audio_path": "ALTER TABLE calls ADD COLUMN audio_path TEXT",
        "raw_analysis": "ALTER TABLE calls ADD COLUMN raw_analysis TEXT",
        "analysis_json": "ALTER TABLE calls ADD COLUMN analysis_json TEXT",
        "transcript_with_speakers": "ALTER TABLE calls ADD COLUMN transcript_with_speakers TEXT",
    }

    with engine.begin() as connection:
        for column_name, statement in migrations.items():
            if column_name not in existing_columns:
                connection.execute(text(statement))
