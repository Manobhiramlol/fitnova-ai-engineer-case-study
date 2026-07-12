"""Lightweight source-agnostic ingestion abstractions for call audio."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


@dataclass
class Call:
    """Represents a call available for processing from a source."""

    call_id: str
    audio_path: str
    source_name: str
    advisor_id: str | None = None
    team_id: str | None = None
    organization_id: str | None = None
    created_at: datetime | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


class CallSource(ABC):
    """Abstract interface for retrieving calls from any ingestion source."""

    @abstractmethod
    def list_calls(self) -> list[Call]:
        """Return all available calls from the source."""

    @abstractmethod
    def get_call(self, call_id: str) -> Call:
        """Return a specific call by identifier."""


class LocalFolderSource(CallSource):
    """Read audio files from a local folder using a simple file-based contract."""

    SUPPORTED_EXTENSIONS = {".wav", ".mp3", ".m4a"}

    def __init__(self, folder_path: str | Path, source_name: str = "local") -> None:
        self.folder_path = Path(folder_path)
        self.source_name = source_name

    def list_calls(self) -> list[Call]:
        if not self.folder_path.exists():
            return []

        calls: list[Call] = []
        for path in sorted(self.folder_path.iterdir()):
            if not path.is_file() or path.suffix.lower() not in self.SUPPORTED_EXTENSIONS:
                continue
            calls.append(self._build_call(path))
        return calls

    def get_call(self, call_id: str) -> Call:
        for call in self.list_calls():
            if call.call_id == call_id:
                return call
        raise KeyError(f"Call not found: {call_id}")

    def _build_call(self, path: Path) -> Call:
        return Call(
            call_id=path.stem,
            audio_path=str(path),
            source_name=self.source_name,
            advisor_id="mock-advisor",
            team_id="mock-team",
            organization_id="mock-organization",
            created_at=datetime.now(timezone.utc),
            metadata={"file_name": path.name, "path": str(path)},
        )


class TelephonySource(CallSource):
    """Mocked telephony source placeholder for future provider integration."""

    def __init__(self, source_name: str = "telephony") -> None:
        self.source_name = source_name

    def list_calls(self) -> list[Call]:
        raise NotImplementedError(
            "TelephonySource is a mocked placeholder. Integrate a real provider to implement list_calls()."
        )

    def get_call(self, call_id: str) -> Call:
        raise NotImplementedError(
            "TelephonySource is a mocked placeholder. Integrate a real provider to implement get_call()."
        )
