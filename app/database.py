"""SQLAlchemy database engine and session management."""

import importlib
from collections.abc import Generator
from functools import lru_cache
from pathlib import Path

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import get_settings


def _ensure_models_imported() -> None:
    """Import ORM models so Base.metadata includes the mapped tables."""
    importlib.import_module("app.models")


class Base(DeclarativeBase):
    """Declarative base for ORM models."""


@lru_cache
def _get_engine(database_url: str) -> Engine:
    """Create and cache the SQLAlchemy engine for a specific database URL."""
    connect_args = {"check_same_thread": False} if database_url.startswith("sqlite") else {}
    return create_engine(database_url, connect_args=connect_args)


def get_engine() -> Engine:
    """Return the SQLAlchemy engine for the active database URL."""
    settings = get_settings()
    return _get_engine(settings.database_url)


@lru_cache
def _get_session_factory(database_url: str) -> sessionmaker[Session]:
    """Create and cache the session factory for a specific database URL."""
    return sessionmaker(autocommit=False, autoflush=False, bind=_get_engine(database_url))


def get_session_factory() -> sessionmaker[Session]:
    """Return the session factory for the active database URL."""
    settings = get_settings()
    return _get_session_factory(settings.database_url)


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
    _ensure_schema_migrations(engine)


def _ensure_schema_migrations(engine: Engine) -> None:
    """Apply SQLite schema migrations for existing databases without deleting the file."""
    inspector = inspect(engine)
    existing_tables = set(inspector.get_table_names())

    if "calls" in existing_tables:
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

    if "feedback" not in existing_tables:
        with engine.begin() as connection:
            connection.execute(text("CREATE TABLE IF NOT EXISTS feedback (id INTEGER NOT NULL, call_id INTEGER NOT NULL, advisor_id TEXT NOT NULL, feedback_text TEXT NOT NULL, status TEXT NOT NULL, created_at DATETIME, PRIMARY KEY (id))"))
