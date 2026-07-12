"""End-to-end call processing pipeline."""

from pathlib import Path

from app.analysis.llm_service import LLMAnalysisService
from app.ingestion.audio_validator import AudioValidator
from app.ingestion.diarization_service import SpeakerDiarizationService
from app.schemas import CallResponse
from app.storage.call_repository import CallRepository
from app.transcription.whisper_service import WhisperTranscriptionService


class CallPipelineService:
    """Orchestrate audio validation, transcription, analysis, and storage."""

    def __init__(
        self,
        audio_validator: AudioValidator,
        transcription_service: WhisperTranscriptionService,
        analysis_service: LLMAnalysisService,
        call_repository: CallRepository,
        diarization_service: SpeakerDiarizationService | None = None,
        project_root: Path | None = None,
    ) -> None:
        self.audio_validator = audio_validator
        self.transcription_service = transcription_service
        self.analysis_service = analysis_service
        self.call_repository = call_repository
        self.diarization_service = diarization_service
        self.project_root = project_root

    def process_call(self, audio_path: str) -> CallResponse:
        """Run the full pipeline for a single audio file."""
        resolved_path = self.audio_validator.resolve_path(audio_path, self.project_root)
        transcript, segments = self.transcription_service.transcribe(resolved_path)
        speaker_labeled_transcript = transcript
        if self.diarization_service is not None:
            speaker_labeled_transcript = self.diarization_service.diarize(
                resolved_path,
                transcript,
                getattr(self.transcription_service, "last_segments", None),
            )

        analysis, raw_analysis = self.analysis_service.analyze(
            speaker_labeled_transcript,
            transcript_segments=segments,
        )
        return self.call_repository.save(
            audio_path=audio_path,
            transcript=speaker_labeled_transcript,
            analysis=analysis,
            raw_analysis=raw_analysis,
            analysis_json=analysis.model_dump(),
            transcript_with_speakers=speaker_labeled_transcript,
        )
