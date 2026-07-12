"""FitNova Call Intelligence API."""

from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, status

from app.analysis.llm_service import LLMAnalysisError
from app.database import get_db, init_db
from app.dependencies import get_call_pipeline
from app.ingestion.sources import Call
from app.ingestion.audio_validator import AudioValidationError
from app.models import Feedback
from app.schemas import CallResponse, FeedbackResponse, FeedbackSubmissionRequest, ProcessCallRequest
from app.services.call_pipeline import CallPipelineService
from app.storage.call_repository import StorageError
from app.transcription.whisper_service import TranscriptionError
from sqlalchemy.orm import Session


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Initialize application resources on startup."""
    init_db()
    yield


app = FastAPI(
    title="FitNova Call Intelligence",
    description="Phase 1 prototype: Audio → Whisper → LLM → SQLite",
    version="0.1.0",
    lifespan=lifespan,
)


@app.get("/health")
def health_check() -> dict[str, str]:
    """Simple health check endpoint."""
    return {"status": "ok"}


@app.post("/process-call", response_model=CallResponse, status_code=status.HTTP_201_CREATED)
def process_call(
    request: ProcessCallRequest,
    pipeline: CallPipelineService = Depends(get_call_pipeline),
) -> CallResponse:
    """Process a sales call audio file through the full analysis pipeline."""
    try:
        call = Call(
            call_id=request.audio_path,
            audio_path=request.audio_path,
            source_name="local",
            advisor_id="mock-advisor",
            team_id="mock-team",
            organization_id="mock-organization",
            created_at=None,
            metadata={"input_path": request.audio_path},
        )
        return pipeline.process_call(call)
    except AudioValidationError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except TranscriptionError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    except LLMAnalysisError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    except StorageError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        ) from exc


@app.post("/feedback", response_model=FeedbackResponse, status_code=status.HTTP_201_CREATED)
def submit_feedback(
    request: FeedbackSubmissionRequest,
    db: Session = Depends(get_db),
) -> FeedbackResponse:
    """Persist advisor feedback for a processed call."""
    feedback = Feedback(
        call_id=request.call_id,
        advisor_id=request.advisor_id,
        feedback_text=request.feedback_text,
        status="Pending",
    )
    try:
        db.add(feedback)
        db.commit()
        db.refresh(feedback)
        return feedback
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
