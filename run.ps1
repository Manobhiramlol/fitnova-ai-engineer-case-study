# FitNova Call Intelligence - one-command dev startup (Windows)
$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ProjectRoot

if (-not (Test-Path ".venv")) {
    python -m venv .venv
}

& .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

if (-not (Test-Path "data\sample_call.wav")) {
    python scripts\generate_sample_audio.py
}

if (-not (Test-Path ".env")) {
    Copy-Item .env.example .env
    Write-Host "Created .env from .env.example — set OPENAI_API_KEY before processing calls."
}

New-Item -ItemType Directory -Force -Path data | Out-Null
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
