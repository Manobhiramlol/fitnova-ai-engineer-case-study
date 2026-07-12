# FitNova Call Intelligence

Phase 1 prototype for analyzing sales call audio with a simple end-to-end pipeline:

**Audio → Whisper → LLM → Validation → SQLite → API Response**

## Project Overview

FitNova Call Intelligence ingests a local audio file, transcribes it with local OpenAI Whisper, analyzes the transcript with an LLM, validates the structured JSON response, stores the result in SQLite, and returns the saved record via FastAPI.

This phase intentionally proves the pipeline works. It is not production-ready.

## Installation

Requirements:

- Python 3.11+
- A Google Gemini API key for LLM analysis
- FFmpeg on your PATH (required by Whisper)

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

On macOS/Linux:

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Environment Setup

1. Copy the example environment file:

   ```powershell
   copy .env.example .env
   ```

2. Edit `.env` and set your Google Gemini API key:

   ```
   GEMINI_API_KEY=AIzaSy...
   ```

## Sample Audio

If `data/sample_call.wav` does not exist, generate one:

```powershell
python scripts/generate_sample_audio.py
```

This uses offline text-to-speech (`pyttsx3`) to create a short synthetic FitNova sales call.

Alternatively, place any supported audio file at `data/sample_call.wav` (`.wav`, `.mp3`, `.m4a`, `.flac`, `.ogg`, `.webm`).

## Running the API

One-command startup (Windows PowerShell, from project root):

```powershell
.\run.ps1
```

Or manually:

```powershell
python scripts/generate_sample_audio.py
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

API docs: http://127.0.0.1:8000/docs

## Example Request

```powershell
curl -X POST "http://127.0.0.1:8000/process-call" ^
  -H "Content-Type: application/json" ^
  -d "{\"audio_path\": \"data/sample_call.wav\"}"
```

Example response:

```json
{
  "id": 1,
  "audio_path": "data/sample_call.wav",
  "transcript": "Hi, this is Alex from FitNova...",
  "score": 7,
  "flags": [
    {
      "issue": "Weak discovery",
      "reason": "The rep did not ask enough follow-up questions about goals."
    }
  ],
  "raw_analysis": "{\"score\": 7, \"flags\": [{\"issue\": \"Weak discovery\", \"reason\": \"...\"}]}",
  "created_at": "2026-07-12T10:30:00"
}
```

## Project Structure

```
fitnova-call-intelligence/
├── app/
│   ├── main.py                 # FastAPI app and routes
│   ├── config.py               # Environment configuration
│   ├── database.py             # SQLAlchemy engine and sessions
│   ├── models.py               # ORM models
│   ├── schemas.py              # Pydantic schemas
│   ├── dependencies.py         # Dependency injection wiring
│   ├── ingestion/              # Audio file validation
│   ├── transcription/          # Whisper transcription service
│   ├── analysis/               # LLM analysis service
│   ├── storage/                # SQLite persistence
│   └── services/               # Pipeline orchestration
├── data/
│   ├── sample_call.wav         # Generated sample audio
│   └── fitnova.db              # SQLite database (created at runtime)
├── scripts/
│   └── generate_sample_audio.py
├── requirements.txt
├── .env.example
└── README.md
```

## Assumptions

- Audio files are local paths accessible to the API process.
- Google Gemini is used for LLM analysis (`gemini-flash-latest` by default).
- Whisper runs locally with the `base` model (first run downloads model weights).
- A single SQLite database file is sufficient for Phase 1.
- Temperature is fixed at `0` for deterministic analysis.
- Invalid LLM JSON triggers exactly one retry before returning HTTP 502.

## Implemented (Phase 1)

- `POST /process-call` end-to-end pipeline
- Local Whisper transcription
- Google Gemini LLM analysis with strict JSON validation
- One retry on invalid LLM output
- SQLite persistence via SQLAlchemy ORM
- Modular services with dependency injection
- Graceful HTTP error handling

## Intentionally Deferred

- Speaker diarization
- Dashboards
- LangGraph agents
- Source-agnostic ingestion adapters
- PII redaction
- Retry queues
- Full issue taxonomy
- Authentication
- Docker
- Background workers
