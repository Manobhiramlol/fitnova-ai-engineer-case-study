"""FastAPI dependency providers for injectable services."""

import os
from functools import lru_cache
from pathlib import Path

from fastapi import Depends
from sqlalchemy.orm import Session

from app.analysis.llm_service import LLMAnalysisService
from app.config import Settings, get_settings
from app.database import get_db
from app.ingestion.audio_validator import AudioValidator
from app.ingestion.diarization_service import SpeakerDiarizationService
from app.ingestion.sources import CallSource, LocalFolderSource, TelephonySource
from app.services.call_pipeline import CallPipelineService
from app.storage.call_repository import CallRepository
from app.transcription.whisper_service import WhisperTranscriptionService

PROJECT_ROOT = Path(__file__).resolve().parent.parent


@lru_cache
def get_whisper_service() -> WhisperTranscriptionService:
    """Return a cached Whisper transcription service."""
    settings = get_settings()
    return WhisperTranscriptionService(model_name=settings.whisper_model)


def get_analysis_service(settings: Settings = Depends(get_settings)) -> LLMAnalysisService:
    """Return an LLM analysis service configured from settings."""
    return LLMAnalysisService(
        api_key=settings.gemini_api_key,
        model=settings.gemini_model,
        temperature=settings.llm_temperature,
        max_retries=1,
    )


def get_audio_validator() -> AudioValidator:
    """Return an audio path validator."""
    return AudioValidator()


@lru_cache
def get_diarization_service() -> SpeakerDiarizationService:
    """Return an optional speaker diarization service."""
    return SpeakerDiarizationService(auth_token=os.getenv("PYANNOTE_AUTH_TOKEN"))


@lru_cache
def get_call_source() -> CallSource:
    """Instantiate the configured call source provider."""
    source_type = os.getenv("CALL_SOURCE", "local").strip().lower()
    if source_type == "local":
        folder = os.getenv("LOCAL_CALLS_FOLDER", "data")
        return LocalFolderSource(folder_path=folder, source_name="local")
    if source_type == "telephony":
        return TelephonySource(source_name="telephony")
    raise RuntimeError(f"Unsupported CALL_SOURCE: {source_type}")


def get_call_pipeline(
    db: Session = Depends(get_db),
    audio_validator: AudioValidator = Depends(get_audio_validator),
    transcription_service: WhisperTranscriptionService = Depends(get_whisper_service),
    analysis_service: LLMAnalysisService = Depends(get_analysis_service),
    diarization_service: SpeakerDiarizationService = Depends(get_diarization_service),
    call_source: CallSource = Depends(get_call_source),
) -> CallPipelineService:
    """Build the call processing pipeline with injected dependencies."""
    return CallPipelineService(
        audio_validator=audio_validator,
        transcription_service=transcription_service,
        analysis_service=analysis_service,
        call_repository=CallRepository(db),
        diarization_service=diarization_service,
        project_root=PROJECT_ROOT,
    )
