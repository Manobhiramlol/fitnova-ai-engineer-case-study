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

## Source-Agnostic Ingestion

Phase 3 introduces a lightweight source abstraction so the processing pipeline no longer depends on audio coming from a single place.

### Architecture

The ingestion layer now uses a small `CallSource` interface with two implementations:

- `LocalFolderSource`: reads local audio files from a configurable folder.
- `TelephonySource`: a mocked placeholder for future provider integration.

The processing pipeline accepts a `Call` object, which contains:

- `call_id`
- `audio_path`
- `source_name`
- `advisor_id` (mocked when unavailable)
- `team_id` (mocked when unavailable)
- `organization_id` (mocked when unavailable)
- `created_at`
- `metadata`

The existing `/process-call` endpoint continues to accept an audio path. Internally it is converted into a `Call` object so the rest of the pipeline can stay source-agnostic.

### Switching Providers

Set the environment variable to choose the ingestion source:

```env
CALL_SOURCE=local
```

Supported values today:

- `local` — works with local audio files from `LOCAL_CALLS_FOLDER` (defaults to `data`)
- `telephony` — mocked and intentionally not implemented

### Implemented vs Mocked Providers

Implemented:

- Local folder ingestion

Mocked placeholders:

- Telephony integration
- CRM integration
- S3 ingestion

## Streamlit Dashboard

## Prototype human-in-the-loop feedback

The advisor dashboard now includes a lightweight contestation workflow for AI-generated flags.

- Each processed call can be expanded in the Advisor view.
- Advisors can enter feedback explaining why they want to contest an analysis.
- Feedback is stored in a simple SQLite `feedback` table with a `Pending` status.
- This is intentionally lightweight and is meant as a prototype only; it does not include manager review UI, notifications, or authentication.

## Production-readiness and edge cases

The pipeline now handles several robustness cases without changing the existing architecture:

- Unsupported or corrupt audio files return a clear validation/transcription error.
- Empty transcripts are persisted with a failure reason and a meaningful response payload.
- Very short calls are still analyzed and tagged with `short-call`.
- Long transcripts are chunked, summarized, and then analyzed.
- Gemini API failures are logged and preserved as raw response text when available.
- The analysis prompt explicitly supports Hindi-English mixed conversations.
- Structured logging records processing, transcription, LLM, and storage timings.

Phase 4 adds a lightweight Streamlit dashboard for reviewing processed call data from SQLite.

### Launch

```powershell
streamlit run app/dashboard.py
```

### Supported pages

- Sales Director
- Team Leader
- Advisor

### Screenshots placeholder

Screenshots will be added in a future iteration.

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
