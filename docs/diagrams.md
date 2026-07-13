# FitNova Call Intelligence – Mermaid Diagrams

This document contains the Mermaid source code for the system architecture, processing sequence, and database schema used in the FitNova Call Intelligence prototype.

---

# 1. High-Level System Architecture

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

# 2. Call Processing Sequence Diagram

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

# 3. Database Entity Relationship Diagram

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