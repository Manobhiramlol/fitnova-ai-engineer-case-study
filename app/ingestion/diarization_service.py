"""Optional speaker diarization support for call transcripts."""

from pathlib import Path

try:
    from pyannote.audio import Pipeline
except ImportError:  # pragma: no cover - handled at runtime
    Pipeline = None


class SpeakerDiarizationError(Exception):
    """Raised when diarization cannot be completed."""


class SpeakerDiarizationService:
    """Label transcript segments with speaker tags when diarization is available."""

    def __init__(self, auth_token: str | None = None) -> None:
        self.auth_token = auth_token
        self._pipeline = None

    def _load_pipeline(self):
        if Pipeline is None:
            raise SpeakerDiarizationError("pyannote.audio is not installed.")

        if self._pipeline is None:
            self._pipeline = Pipeline.from_pretrained(
                "pyannote/speaker-diarization-3.1",
                use_auth_token=self.auth_token,
            )
        return self._pipeline

    def diarize(self, audio_path: Path, transcript: str, whisper_segments: list[dict] | None = None) -> str:
        """Return a speaker-labeled transcript or fall back to the original transcript."""
        if not whisper_segments:
            return transcript

        try:
            pipeline = self._load_pipeline()
            diarization = pipeline(str(audio_path))
            speaker_map: dict[str, str] = {}
            speaker_counter = 0
            labeled_lines: list[str] = []

            for segment in whisper_segments:
                segment_text = (segment.get("text") or "").strip()
                if not segment_text:
                    continue

                segment_start = float(segment.get("start", 0.0) or 0.0)
                segment_end = float(segment.get("end", segment_start) or segment_start)
                matching_speakers: list[str] = []

                for turn, _, speaker in diarization.itertracks(yield_label=True):
                    if turn.start < segment_end and turn.end > segment_start:
                        matching_speakers.append(speaker or "speaker_0")

                if matching_speakers:
                    speaker_key = sorted(set(matching_speakers))[0]
                    if speaker_key not in speaker_map:
                        speaker_counter += 1
                        speaker_map[speaker_key] = f"Speaker {speaker_counter}"
                    labeled_lines.append(f"{speaker_map[speaker_key]}: {segment_text}")
                else:
                    labeled_lines.append(segment_text)

            if labeled_lines:
                return "\n".join(labeled_lines)
        except Exception:
            pass

        return transcript
