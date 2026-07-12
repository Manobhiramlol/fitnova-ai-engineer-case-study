"""End-to-end call processing pipeline."""

import logging
import time
from pathlib import Path

from app.analysis.llm_service import LLMAnalysisService
from app.ingestion.audio_validator import AudioValidator
from app.ingestion.diarization_service import SpeakerDiarizationService
from app.ingestion.sources import Call
from app.schemas import AnalysisResult, CallResponse
from app.storage.call_repository import CallRepository
from app.transcription.whisper_service import TranscriptionError, WhisperTranscriptionService

logger = logging.getLogger("fitnova.pipeline")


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

    def process_call(self, audio_path: str | Call) -> CallResponse:
        """Run the full pipeline for a single audio file or a generic Call object."""
        start_time = time.perf_counter()
        call = audio_path if isinstance(audio_path, Call) else self._build_call_from_audio_path(audio_path)

        try:
            resolved_path = self.audio_validator.resolve_path(call.audio_path, self.project_root)
        except Exception as exc:
            logger.exception("Audio validation failed", extra={"audio_path": call.audio_path, "error": str(exc)})
            raise

        transcription_started = time.perf_counter()
        try:
            transcript, segments = self.transcription_service.transcribe(resolved_path)
        except TranscriptionError as exc:
            logger.exception("Transcription failed", extra={"audio_path": call.audio_path, "error": str(exc)})
            raise
        transcription_duration = time.perf_counter() - transcription_started

        if not transcript or len(transcript.split()) < 15:
            analysis = AnalysisResult(
                overall_score=0,
                needs_discovery=0,
                rapport=0,
                objection_handling=0,
                compliance=0,
                trial_booking=0,
                summary="Transcript was empty or too short to analyze reliably.",
                issue_tags=["short-call"] if len(transcript.split()) < 15 and transcript.strip() else [],
                flags=[],
                score=0,
                failure_reason="Empty or very short transcript" if not transcript else "Very short transcript",
                status="partial",
            )
            raw_analysis = ""
            response = self.call_repository.save(
                audio_path=call.audio_path,
                transcript=transcript,
                analysis=analysis,
                raw_analysis=raw_analysis,
                analysis_json=analysis.model_dump(),
                transcript_with_speakers=transcript,
            )
            logger.info(
                "Processed short or empty transcript",
                extra={
                    "audio_path": call.audio_path,
                    "processing_time": time.perf_counter() - start_time,
                    "transcription_duration": transcription_duration,
                    "llm_duration": 0.0,
                    "storage_duration": 0.0,
                },
            )
            return response

        speaker_labeled_transcript = transcript
        if self.diarization_service is not None:
            speaker_labeled_transcript = self.diarization_service.diarize(
                resolved_path,
                transcript,
                getattr(self.transcription_service, "last_segments", None),
            )

        llm_started = time.perf_counter()
        analysis, raw_analysis = self.analysis_service.analyze(
            self._prepare_transcript_for_llm(speaker_labeled_transcript),
            transcript_segments=segments,
        )
        llm_duration = time.perf_counter() - llm_started

        if not analysis.issue_tags:
            analysis.issue_tags = []
        if len(transcript.split()) < 15 and "short-call" not in analysis.issue_tags:
            analysis.issue_tags.append("short-call")

        storage_started = time.perf_counter()
        response = self.call_repository.save(
            audio_path=call.audio_path,
            transcript=speaker_labeled_transcript,
            analysis=analysis,
            raw_analysis=raw_analysis,
            analysis_json=analysis.model_dump(),
            transcript_with_speakers=speaker_labeled_transcript,
        )
        storage_duration = time.perf_counter() - storage_started

        logger.info(
            "Processed call",
            extra={
                "audio_path": call.audio_path,
                "processing_time": time.perf_counter() - start_time,
                "transcription_duration": transcription_duration,
                "llm_duration": llm_duration,
                "storage_duration": storage_duration,
            },
        )
        return response

    def _prepare_transcript_for_llm(self, transcript: str) -> str:
        """Chunk long transcripts to stay within Gemini-style context limits."""
        words = transcript.split()
        if len(words) <= 1800:
            return transcript

        chunks = []
        for index in range(0, len(words), 1500):
            chunk = " ".join(words[index:index + 1500])
            chunks.append(chunk)

        summaries = []
        for chunk in chunks:
            summary = self.analysis_service.summarize_text(chunk)
            summaries.append(summary)

        return "\n\n".join(summaries)

    def _build_call_from_audio_path(self, audio_path: str) -> Call:
        """Create a lightweight Call object for backward-compatible endpoint input."""
        return Call(
            call_id=audio_path,
            audio_path=audio_path,
            source_name="local",
            advisor_id="mock-advisor",
            team_id="mock-team",
            organization_id="mock-organization",
            created_at=None,
            metadata={"input_path": audio_path},
        )
