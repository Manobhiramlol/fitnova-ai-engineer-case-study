# FitNova Call Intelligence

An end-to-end AI-powered sales call quality analysis system that automatically ingests sales calls, performs transcription and speaker diarization, analyzes call quality using an LLM, stores structured insights in SQLite, visualizes results through role-based dashboards, and supports advisor feedback through a human-in-the-loop workflow.

**Pipeline**

Audio Source → Source-Agnostic Ingestion → Whisper Transcription → Speaker Diarization → LLM Analysis → JSON Validation → SQLite Storage → Streamlit Dashboard → Human Feedback

---

# Project Overview

FitNova Call Intelligence is a functional end-to-end prototype developed for the FitNova AI Engineer Internship case study.

The system automatically processes sales calls by:

- Ingesting audio from a configurable source
- Validating audio files
- Transcribing speech using Whisper
- Performing speaker diarization
- Analyzing conversations using a Large Language Model
- Scoring call quality
- Detecting coaching opportunities
- Persisting structured results
- Visualizing insights through dashboards
- Allowing advisors to contest AI-generated analysis through a lightweight feedback workflow

The implementation focuses on modularity, extensibility, and demonstrating the complete business workflow while intentionally keeping enterprise integrations lightweight.

---

# Features

- Source-agnostic call ingestion
- Audio validation
- Whisper speech-to-text transcription
- Speaker diarization
- LLM-based call quality analysis
- Rubric-based scoring
- Issue detection with timestamps and severity
- Structured JSON validation
- SQLite persistence
- Role-based Streamlit dashboards
- Human-in-the-loop advisor feedback
- Edge-case handling
- Modular service-oriented architecture

---

# Installation

## Requirements

- Python 3.11+
- Google Gemini API Key
- FFmpeg

Create a virtual environment

### Windows

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### macOS / Linux

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

---

# Environment Setup

Copy

```powershell
copy .env.example .env
```

Configure

```
GEMINI_API_KEY=YOUR_API_KEY
```

---

# Sample Audio

Generate sample audio

```powershell
python scripts/generate_sample_audio.py
```

or place any supported audio file inside

```
data/
```

Supported formats

- wav
- mp3
- m4a
- flac
- ogg
- webm

---

# Running the API

Windows

```powershell
.\run.ps1
```

or

```powershell
python scripts/generate_sample_audio.py

uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Swagger UI

```
http://127.0.0.1:8000/docs
```

---

# Example Request

```powershell
curl -X POST "http://127.0.0.1:8000/process-call" ^
-H "Content-Type: application/json" ^
-d "{\"audio_path\":\"data/sample_call.wav\"}"
```

---

# Source-Agnostic Ingestion

The ingestion layer is independent of the underlying telephony provider.

Current implementations

- Local Folder Source

Mocked adapters

- Telephony
- CRM Export
- Cloud Storage

The processing pipeline accepts a generic Call object containing

- call_id
- audio_path
- advisor_id
- team_id
- organization_id
- source_name
- metadata

This allows new providers to be added without modifying the processing pipeline.

Switch providers

```
CALL_SOURCE=local
```

---

# Dashboard

The Streamlit dashboard provides role-based visibility into processed calls.

## Sales Director

- Organization-level metrics
- Overall quality trends
- High severity issues

## Team Leader

- Team performance
- Advisor comparison
- Coaching opportunities

## Advisor

- Personal call history
- Detailed transcript review
- Contest Analysis workflow

Launch

```powershell
streamlit run app/dashboard.py
```

---

# Human-in-the-Loop Feedback

The Advisor dashboard includes a lightweight contestation workflow.

Advisors can

- Review AI-generated analysis
- Submit contestation feedback
- Store feedback in SQLite

Feedback entries contain

- Call ID
- Advisor ID
- Feedback
- Status
- Timestamp

The prototype stores feedback with a default status of

```
Pending
```

---

# Edge Case Handling

The pipeline currently handles

- Unsupported audio
- Corrupt audio
- Empty transcripts
- Very short calls
- Long transcript chunking
- Gemini API failures
- Hindi-English mixed conversations
- Structured JSON validation
- Retry on invalid model output
- Processing and storage logging

---

# Project Structure

```
fitnova-call-intelligence/

app/
data/
scripts/
docs/

requirements.txt

README.md
```

---

# Assumptions

- Local Whisper transcription
- Google Gemini for LLM analysis
- SQLite database
- Deterministic temperature = 0
- Local audio processing
- Source adapters are extensible

---

# Implemented Features

- Source-agnostic ingestion
- Whisper transcription
- Speaker diarization
- LLM analysis
- Rubric-based scoring
- Issue taxonomy
- JSON schema validation
- Retry handling
- SQLite persistence
- Streamlit dashboards
- Advisor contestation workflow
- Edge-case handling

---

# Future Enhancements

- Live telephony integrations
- CRM integrations
- Authentication & RBAC
- Background workers
- Queue-based processing
- PostgreSQL
- Docker deployment
- Cloud object storage
- Manager review workflow
- Model retraining pipeline

---

# Documentation

Additional documentation is available in the **docs/** directory.

- architecture.md
- diagrams.md
- design_decisions.md

---

# Technologies Used

- Python
- FastAPI
- Streamlit
- OpenAI Whisper
- Google Gemini
- SQLAlchemy
- SQLite
- Pydantic
- FFmpeg

---

# License

Developed as part of the FitNova AI Engineer Internship Take-Home Assignment.