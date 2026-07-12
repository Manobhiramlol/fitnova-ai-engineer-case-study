"""SQLite persistence for call analysis records."""

import json
import logging
import time

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.models import Call
from app.schemas import AnalysisResult, CallResponse, FlagItem

logger = logging.getLogger("fitnova.storage")


class StorageError(Exception):
    """Raised when persisting a call record fails."""


class CallRepository:
    """Persist and retrieve call analysis records."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def save(
        self,
        audio_path: str,
        transcript: str,
        analysis: AnalysisResult,
        raw_analysis: str,
        analysis_json: dict | None = None,
        transcript_with_speakers: str | None = None,
    ) -> CallResponse:
        """Store a transcript and its analysis, returning the saved record."""
        storage_started = time.perf_counter()
        try:
            call = Call(
                audio_path=audio_path,
                transcript=transcript,
                score=analysis.score,
                flags_json=json.dumps([flag.model_dump() for flag in analysis.flags]),
                raw_analysis=raw_analysis,
                analysis_json=json.dumps(analysis_json or analysis.model_dump()),
                transcript_with_speakers=transcript_with_speakers,
            )
            self.db.add(call)
            self.db.commit()
            self.db.refresh(call)
            logger.info(
                "Saved call",
                extra={"audio_path": audio_path, "storage_duration": time.perf_counter() - storage_started},
            )
            return self._to_response(call)
        except SQLAlchemyError as exc:
            self.db.rollback()
            raise StorageError(f"Database error while saving call: {exc}") from exc

    def _to_response(self, call: Call) -> CallResponse:
        """Convert an ORM model to an API response schema."""
        flags_data = json.loads(call.flags_json)
        flags = [FlagItem.model_validate(item) for item in flags_data]
        analysis_payload = {}
        if call.analysis_json:
            analysis_payload = json.loads(call.analysis_json)

        return CallResponse(
            id=call.id,
            audio_path=call.audio_path,
            transcript=call.transcript,
            score=call.score,
            flags=flags,
            raw_analysis=call.raw_analysis,
            created_at=call.created_at,
            overall_score=analysis_payload.get("overall_score", call.score),
            needs_discovery=analysis_payload.get("needs_discovery"),
            rapport=analysis_payload.get("rapport"),
            objection_handling=analysis_payload.get("objection_handling"),
            compliance=analysis_payload.get("compliance"),
            trial_booking=analysis_payload.get("trial_booking"),
            summary=analysis_payload.get("summary", ""),
            issue_tags=analysis_payload.get("issue_tags", []),
            failure_reason=analysis_payload.get("failure_reason"),
            status=analysis_payload.get("status"),
        )
