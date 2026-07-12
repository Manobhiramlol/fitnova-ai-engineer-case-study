"""Audio file validation for ingestion."""

from pathlib import Path


class AudioValidationError(Exception):
    """Raised when an audio file cannot be used for processing."""


class AudioValidator:
    """Verify that an audio file exists and is readable."""

    SUPPORTED_EXTENSIONS = {".wav", ".mp3", ".m4a", ".flac", ".ogg", ".webm"}

    def resolve_path(self, audio_path: str, project_root: Path | None = None) -> Path:
        """Resolve and validate the audio file path."""
        path = Path(audio_path)
        if not path.is_absolute() and project_root is not None:
            path = project_root / path

        path = path.resolve()

        if not path.exists():
            raise AudioValidationError(f"Audio file not found: {path}")

        if not path.is_file():
            raise AudioValidationError(f"Path is not a file: {path}")

        if path.suffix.lower() not in self.SUPPORTED_EXTENSIONS:
            raise AudioValidationError(
                f"Unsupported audio format '{path.suffix}'. "
                f"Supported: {', '.join(sorted(self.SUPPORTED_EXTENSIONS))}"
            )

        try:
            if path.stat().st_size == 0:
                raise AudioValidationError(f"Audio file is empty: {path}")
            with path.open("rb") as handle:
                handle.read(16)
        except AudioValidationError:
            raise
        except OSError as exc:
            raise AudioValidationError(f"Audio file is unreadable or corrupt: {path}") from exc

        return path
