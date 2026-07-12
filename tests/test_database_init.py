import sqlite3
from pathlib import Path

from app.database import Base, init_db
from app.models import Call


def test_init_db_creates_calls_table(tmp_path, monkeypatch):
    db_path = tmp_path / "test.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path}")
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")

    import importlib
    import app.config
    import app.database

    importlib.reload(app.config)
    importlib.reload(app.database)

    Base.metadata.clear()
    from app import models as models_module
    importlib.reload(models_module)

    init_db()

    conn = sqlite3.connect(db_path)
    try:
        tables = conn.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name").fetchall()
        assert ("calls",) in tables
    finally:
        conn.close()
