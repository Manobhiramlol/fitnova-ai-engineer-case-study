#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

if [ ! -d .venv ]; then
  python3.11 -m venv .venv
fi

source .venv/bin/activate
pip install -r requirements.txt

if [ ! -f data/sample_call.wav ]; then
  python scripts/generate_sample_audio.py
fi

if [ ! -f .env ]; then
  cp .env.example .env
  echo "Created .env from .env.example — set OPENAI_API_KEY before processing calls."
fi

mkdir -p data
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
