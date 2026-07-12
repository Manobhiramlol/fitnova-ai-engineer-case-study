import importlib
import sqlite3

import app.config as config_module
import app.database as database_module
import app.main as main_module
from app.schemas import FeedbackSubmissionRequest


def test_feedback_endpoint_persists_feedback(tmp_path, monkeypatch):
    db_path = tmp_path / "feedback.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path}")
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")

    importlib.reload(config_module)
    importlib.reload(database_module)
    importlib.reload(main_module)
    config_module.get_settings.cache_clear()
    database_module._get_engine.cache_clear()
    database_module._get_session_factory.cache_clear()

    main_module.init_db()

    request = FeedbackSubmissionRequest(
        call_id=42,
        advisor_id="advisor-1",
        feedback_text="The summary missed the objection handling segment.",
    )
    response = main_module.submit_feedback(request, db=database_module.get_session_factory()())

    conn = sqlite3.connect(db_path)
    try:
        saved_rows = conn.execute("SELECT call_id, advisor_id, feedback_text, status FROM feedback").fetchall()
        assert saved_rows == [(42, "advisor-1", "The summary missed the objection handling segment.", "Pending")]
    finally:
        conn.close()

    assert response.call_id == 42
    assert response.advisor_id == "advisor-1"
    assert response.feedback_text == "The summary missed the objection handling segment."
    assert response.status == "Pending"
