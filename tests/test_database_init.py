import sqlite3
import importlib

import app.config as config_module
import app.database as database_module
from app.database import init_db


def _reload_database_modules():
    importlib.reload(config_module)
    importlib.reload(database_module)
    config_module.get_settings.cache_clear()
    database_module._get_engine.cache_clear()
    database_module._get_session_factory.cache_clear()


def test_init_db_creates_calls_and_feedback_tables(tmp_path, monkeypatch):
    db_path = tmp_path / "test.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path}")
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")

    _reload_database_modules()
    init_db()

    conn = sqlite3.connect(db_path)
    try:
        tables = conn.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name").fetchall()
        assert ("calls",) in tables
        assert ("feedback",) in tables
    finally:
        conn.close()


def test_init_db_adds_feedback_table_to_existing_database(tmp_path, monkeypatch):
    db_path = tmp_path / "existing.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path}")
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")

    _reload_database_modules()
    init_db()

    conn = sqlite3.connect(db_path)
    try:
        conn.execute("CREATE TABLE IF NOT EXISTS feedback (id INTEGER PRIMARY KEY AUTOINCREMENT)")
        conn.commit()
    finally:
        conn.close()

    init_db()

    conn = sqlite3.connect(db_path)
    try:
        tables = conn.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name").fetchall()
        assert ("feedback",) in tables
    finally:
        conn.close()
