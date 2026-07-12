"""Local Whisper transcription service."""

from pathlib import Path

try:
    import whisper  # type: ignore
except ModuleNotFoundError:  # pragma: no cover - optional dependency in test environments
    whisper = None


class TranscriptionError(Exception):
    """Raised when audio transcription fails."""


class WhisperTranscriptionService:
    """Transcribe audio files using a local OpenAI Whisper model."""

    def __init__(self, model_name: str = "base") -> None:
        self.model_name = model_name
        self._model = None
        self.last_segments: list[dict] | None = None

    def _load_model(self):
        """Lazy-load the Whisper model on first use."""
        if whisper is None:
            raise TranscriptionError("Whisper is not installed. Install the optional dependency to enable transcription.")
        if self._model is None:
            self._model = whisper.load_model(self.model_name)
        return self._model

    def transcribe(self, audio_path: Path) -> tuple[str, list[dict]]:
        """Transcribe an audio file and return the full transcript plus timestamped segments."""
        try:
            model = self._load_model()
            result = model.transcribe(str(audio_path), fp16=False)
            self.last_segments = result.get("segments") or []
            transcript = (result.get("text") or "").strip()
            if not transcript:
                raise TranscriptionError("Whisper returned an empty transcript.")
            return transcript, self.last_segments
        except TranscriptionError:
            raise
        except Exception as exc:
            raise TranscriptionError(f"Audio file is unreadable or corrupt: {exc}") from exc
