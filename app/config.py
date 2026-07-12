"""Application configuration loaded from environment variables."""

import os
from functools import lru_cache

from dotenv import load_dotenv
from pydantic import BaseModel, Field

load_dotenv()


DEFAULT_GEMINI_MODEL = "gemini-flash-latest"


class Settings(BaseModel):
    """Runtime settings for FitNova Call Intelligence."""

    gemini_api_key: str = Field(..., alias="GEMINI_API_KEY")
    gemini_model: str = Field(default=DEFAULT_GEMINI_MODEL, alias="GEMINI_MODEL")
    database_url: str = Field(default="sqlite:///./data/fitnova.db", alias="DATABASE_URL")
    whisper_model: str = Field(default="base", alias="WHISPER_MODEL")
    llm_temperature: float = Field(default=0.0, alias="LLM_TEMPERATURE")

    model_config = {"populate_by_name": True}


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings."""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is required. Copy .env.example to .env and set your key.")

    return Settings(
        GEMINI_API_KEY=api_key,
        GEMINI_MODEL=os.getenv("GEMINI_MODEL", DEFAULT_GEMINI_MODEL),
        DATABASE_URL=os.getenv("DATABASE_URL", "sqlite:///./data/fitnova.db"),
        WHISPER_MODEL=os.getenv("WHISPER_MODEL", "base"),
        LLM_TEMPERATURE=float(os.getenv("LLM_TEMPERATURE", "0.0")),
    )
