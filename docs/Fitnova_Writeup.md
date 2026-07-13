# FitNova AI Engineer Internship Case Study

---
# Table of Contents

1. Introduction
2. System Design
3. Analysis Engine
4. Data & Storage
5. Processing Workflow
6. Design Decisions
7. Trade-offs
8. Future Improvements
9. Conclusion

---
## Introduction

FitNova Call Intelligence is an end-to-end AI-powered sales call quality analysis system designed to automate the manual quality assurance process for sales teams. Instead of manually reviewing only a small subset of calls, the system processes every sales call by transcribing conversations, identifying speakers, evaluating call quality using a Large Language Model (LLM), storing structured insights, and presenting actionable coaching information through role-based dashboards.

The solution also introduces a lightweight human-in-the-loop workflow that enables advisors to contest AI-generated analysis, creating a foundation for continuous improvement and future model refinement.

---

# A. System Design

## High-Level System Architecture

```mermaid
flowchart TD

A([Audio Source])

B[/Source-Agnostic Ingestion<br/>FastAPI Service/]

C{{Audio Validation}}

D[Whisper Transcription]

E[Speaker Diarization]

F[LLM Analysis]

G{{JSON Validation}}

H[(SQLite Storage)]

I[Streamlit Dashboard]

J[Sales Director]

K[Team Leader]

L[Advisor]

M[/Contest Analysis/]

N[(Feedback Table)]

A --> B
B --> C
C --> D
D --> E
E --> F
F --> G
G --> H

H --> I

I --> J
I --> K
I --> L

L --> M
M --> N
N -. Feedback Stored .-> H

style A fill:#D6EAF8,stroke:#21618C,stroke-width:2px,color:#000
style B fill:#D6EAF8,stroke:#21618C,stroke-width:2px,color:#000

style C fill:#FCF3CF,stroke:#B7950B,stroke-width:2px,color:#000
style G fill:#FCF3CF,stroke:#B7950B,stroke-width:2px,color:#000

style D fill:#D5F5E3,stroke:#1E8449,stroke-width:2px,color:#000
style E fill:#D5F5E3,stroke:#1E8449,stroke-width:2px,color:#000
style F fill:#D5F5E3,stroke:#1E8449,stroke-width:2px,color:#000

style H fill:#FADBD8,stroke:#922B21,stroke-width:2px,color:#000
style N fill:#FADBD8,stroke:#922B21,stroke-width:2px,color:#000

style I fill:#EBDEF0,stroke:#6C3483,stroke-width:2px,color:#000
style J fill:#EBDEF0,stroke:#6C3483,stroke-width:2px,color:#000
style K fill:#EBDEF0,stroke:#6C3483,stroke-width:2px,color:#000
style L fill:#EBDEF0,stroke:#6C3483,stroke-width:2px,color:#000

style M fill:#FDEBD0,stroke:#CA6F1E,stroke-width:2px,color:#000

linkStyle default stroke:#555555,stroke-width:2px
```

---

The architecture follows a modular pipeline where each component performs a single responsibility. This modular design makes the system easier to maintain, extend, and integrate with additional providers in the future.
The architecture is organized into five logical layers:

- Ingestion Layer
- Processing Layer
- AI Analysis Layer
- Storage Layer
- Presentation Layer

The end-to-end workflow consists of:

1. Source-Agnostic Ingestion
2. Audio Validation
3. Whisper Transcription
4. Speaker Diarization
5. LLM-Based Analysis
6. JSON Validation
7. SQLite Storage
8. Streamlit Dashboard
9. Human Feedback Workflow

---

## Source-Agnostic Ingestion

The ingestion layer is intentionally designed to be independent of any specific telephony or CRM platform.

Currently implemented:

- Local Folder Source

Prototype adapters:

- Telephony Provider
- CRM Export
- Cloud Storage

Incoming audio is converted into a generic **Call** object containing:

- Call ID
- Audio Path
- Advisor ID
- Team ID
- Organization ID
- Source Name
- Metadata

This abstraction allows additional providers to be integrated without changing the downstream processing pipeline.

---

## Audio Validation

Before transcription begins, every audio file is validated.

Validation includes:

- File existence
- Supported audio format
- Audio readability
- Corrupted file detection

Invalid files are rejected with meaningful error messages before entering the AI pipeline.

---

## Transcription and Speaker Diarization

The transcription stage uses OpenAI Whisper to convert speech into text.

Speaker diarization assigns speaker labels so the system can distinguish between advisor and customer conversations.

For long conversations, transcripts are automatically chunked before LLM analysis to remain within context limits.

---

## Analysis Engine Overview

The LLM evaluates every conversation and generates:

- Overall quality score
- Needs Discovery score
- Rapport score
- Objection Handling score
- Compliance score
- Trial Booking score
- Coaching Summary
- Issue Tags
- Timestamped Flags
- Supporting Quotes
- Severity Levels

Responses are validated against a predefined JSON schema before storage.

---

## Storage Layer

Analysis results are stored inside SQLite.

Two tables are maintained.

### Calls

Stores:

- Audio path
- Transcript
- Structured analysis
- Flags
- Scores
- Speaker transcript
- Creation timestamp

### Feedback

Stores:

- Call ID
- Advisor ID
- Feedback
- Status
- Timestamp

---

## Dashboard Layer

Three role-based dashboards are provided.

### Sales Director

- Organization performance
- Average quality score
- High-severity issues
- Overall trends

### Team Leader

- Team performance
- Advisor comparison
- Coaching opportunities
- Call review

### Advisor

- Personal call history
- Transcript review
- AI-generated analysis
- Contest Analysis workflow

---

## Human-in-the-Loop Feedback

Advisors can contest AI-generated analysis directly from the Advisor dashboard.

Each submission stores:

- Advisor ID
- Call ID
- Feedback
- Status
- Timestamp

New submissions are automatically marked as **Pending**, enabling future manager review workflows.

---

# B. Analysis Engine

## Scoring Rubric

Each call is evaluated across multiple dimensions.

| Metric | Description |
|---------|-------------|
| Needs Discovery | Understanding customer goals before pitching |
| Rapport | Relationship building and conversational quality |
| Objection Handling | Ability to address customer concerns |
| Compliance | Following sales guidelines and avoiding misleading claims |
| Trial Booking | Effectiveness in moving the customer toward the next step |

Individual rubric scores are aggregated to produce an overall call quality score. Advisor scores are calculated as the average of all processed calls for a particular advisor. Team scores are derived by averaging advisor scores within a team, while organization-level scores represent the average performance across all teams. This hierarchical aggregation enables performance comparison at multiple organizational levels.

---

## Issue Taxonomy

The prototype uses a predefined issue taxonomy to categorize coaching opportunities identified during call analysis. Each detected issue includes a severity level, supporting quote, timestamp, and explanation.

The current taxonomy includes:

| Issue Category | Severity |
|----------------|----------|
| Weak Needs Discovery | Medium |
| Over-Promising Results | High |
| Price Before Value | Medium |
| Missing Trial Booking | Medium |
| Weak Objection Handling | Medium |
| Compliance Risk | High |
| Talking Over Customer | Low |
| Poor Rapport | Medium |

The taxonomy is extensible and can be expanded with additional coaching categories as business requirements evolve.

Each detected issue contains:

- Severity
- Timestamp
- Supporting Quote
- Reason

---

## Reliable Tagging

To improve consistency, the LLM is instructed to return only structured JSON following a predefined schema.

The implementation includes:

- Deterministic temperature
- JSON schema validation
- Retry on invalid output
- Timestamp validation
- Structured parsing
- Error handling

This minimizes hallucinated responses and ensures downstream components receive consistent data.

---

## Edge Case Handling

The system currently handles several realistic failure scenarios.

- Unsupported audio formats
- Corrupted audio files
- Empty transcripts
- Very short calls
- Long transcript chunking
- Hindi-English mixed conversations
- Invalid LLM JSON
- API failures with retry
- Processing logs

---

# C. Data & Storage

## Database Design

```mermaid
erDiagram

CALLS {

int id PK

string audio_path

string transcript

int score

string flags_json

string raw_analysis

string analysis_json

string transcript_with_speakers

datetime created_at

}

FEEDBACK {

int id PK

int call_id FK

string advisor_id

string feedback_text

string status

datetime created_at

}

CALLS ||--o{ FEEDBACK : has
```

The system stores structured analysis results inside SQLite.

The database currently contains two primary tables:

- Calls
- Feedback

The Calls table stores transcripts, analysis results, flags, and scores.

The Feedback table stores advisor contestation requests linked to processed calls.

The prototype currently stores advisor, team, and organization information as metadata, while the architecture allows these entities to be normalized into separate tables in a production deployment.

---

## Input Data

Each incoming call contains:

- Audio file
- Call metadata
- Advisor information
- Team information
- Organization information
- Source information

---

## Output Data

After processing, the system produces:

- Transcript
- Speaker-labelled transcript
- Quality scores
- Coaching summary
- Issue tags
- Timestamped flags
- Supporting quotes
- Feedback history

---

# Processing Workflow

```mermaid
sequenceDiagram

actor User

participant API as FastAPI API

participant Pipeline as Call Pipeline

participant Validator as Audio Validator

participant Whisper as Whisper

participant LLM as LLM Analysis

participant DB as SQLite

participant Dashboard as Streamlit Dashboard

User->>API: POST /process-call

API->>Pipeline: process_call()

Pipeline->>Validator: Validate audio

Validator-->>Pipeline: Valid audio

Pipeline->>Whisper: Transcribe audio

Whisper-->>Pipeline: Transcript + Segments

Pipeline->>LLM: Analyze transcript

LLM-->>Pipeline: Structured JSON

Pipeline->>DB: Store call analysis

DB-->>Pipeline: Saved successfully

Pipeline-->>API: CallResponse

Dashboard->>DB: Load processed calls

DB-->>Dashboard: Calls + Feedback
```

---

The processing workflow begins with a call entering the ingestion layer.

The audio is validated before being transcribed by Whisper.

Speaker diarization labels each conversation segment.

The transcript is analyzed by the LLM, producing structured JSON containing scores, issue tags, and coaching feedback.

The validated output is stored in SQLite and immediately becomes available through the Streamlit dashboard.

If an advisor disagrees with the generated analysis, feedback can be submitted through the Advisor dashboard and stored for future review.

---

# Design Decisions

Several technology choices were made to balance implementation complexity with extensibility.

### FastAPI

Selected for high-performance REST APIs, automatic OpenAPI documentation, dependency injection, and Pydantic integration.

### Whisper

Chosen for multilingual speech recognition and strong offline transcription quality.

### Speaker Diarization

Separates advisor and customer speech, improving coaching accuracy and analysis quality.

### Google Gemini

Provides reliable conversational reasoning and structured JSON generation for sales call analysis.

### SQLite

Chosen because it is lightweight, serverless, and appropriate for an end-to-end working prototype.

### Streamlit

Provides rapid dashboard development without requiring a separate frontend framework.

### Source-Agnostic Ingestion

The ingestion layer accepts a generic Call object rather than depending on a single telephony provider, making future integrations significantly easier.

### Human Feedback Workflow

Advisor contestation was implemented as a lightweight workflow where submissions are stored with a Pending status for future review.

---

# Trade-offs

To keep the prototype focused on the assignment objectives, several engineering trade-offs were made.

- SQLite instead of PostgreSQL
- Local folder ingestion instead of live telephony APIs
- Lightweight feedback workflow without authentication
- Synchronous processing instead of background workers
- Mock provider adapters instead of production integrations

These choices reduce implementation complexity while maintaining a modular architecture suitable for future expansion.

---

# Future Improvements

Potential enhancements include:

- Live telephony integrations
- CRM integrations
- PostgreSQL
- Authentication and Role-Based Access Control
- Background workers
- Queue-based processing
- Cloud object storage
- Manager review workflow
- Model retraining using advisor feedback
- Monitoring and observability

---

# Conclusion

FitNova Call Intelligence demonstrates a complete end-to-end AI-powered sales call quality analysis pipeline. The system automates transcription, speaker diarization, call scoring, issue detection, structured storage, dashboard visualization, and advisor feedback while maintaining a modular architecture that supports future expansion. The prototype satisfies the assignment objective by processing calls from ingestion through analysis, persistence, and visualization, providing a practical foundation for scalable sales quality automation.

---

# Assignment Coverage

The prototype satisfies the primary objectives of the FitNova AI Engineer Internship assignment by implementing:

- End-to-end automated processing pipeline
- Source-agnostic ingestion
- AI-powered transcription and speaker diarization
- LLM-based quality scoring
- Structured issue detection
- SQLite persistence
- Role-based dashboards
- Human-in-the-loop advisor feedback
- Robust edge-case handling

The implementation is modular, extensible, and demonstrates a complete working prototype capable of processing calls from ingestion through analysis, storage, visualization, and feedback.