"""LLM-based sales call analysis service."""

import json
import logging
import re

from pydantic import ValidationError

try:
    from google import genai
    from google.genai import types
except ImportError:  # pragma: no cover - exercised in offline test environments
    genai = None
    types = None

from app.config import DEFAULT_GEMINI_MODEL
from app.schemas import AnalysisResult

logger = logging.getLogger("fitnova.llm")

ANALYSIS_SYSTEM_PROMPT = """You are a sales call quality analyst for FitNova, a fitness company.
Analyze the provided sales call transcript and return ONLY valid JSON with no markdown or extra text.
The transcript may contain Hindi-English mixed conversations. Treat code-switched language naturally and do not require English-only content.

Required JSON schema:
{
  "overall_score": <integer from 1 to 10>,
  "needs_discovery": <integer from 1 to 10>,
  "rapport": <integer from 1 to 10>,
  "objection_handling": <integer from 1 to 10>,
  "compliance": <integer from 1 to 10>,
  "trial_booking": <integer from 1 to 10>,
  "summary": "<brief coaching summary>",
  "issue_tags": ["<short tag>"],
  "flags": [
    {
      "issue": "<short issue label>",
      "severity": "Low|Medium|High",
      "timestamp": "<mm:ss>",
      "quote": "<quoted excerpt>",
      "reason": "<brief explanation>"
    }
  ]
}

Scoring guide:
- 10: Excellent discovery, rapport, objection handling, compliance, and close attempt
- 7-9: Solid call with minor gaps
- 4-6: Noticeable issues that hurt conversion
- 1-3: Major problems or poor sales execution

Return an empty flags array if no issues are found. Use the rubric values to derive overall_score as the rounded average of the five rubric scores.
Use ONLY the timestamps provided in the transcript segments. Never fabricate timestamps. Select the timestamp corresponding to the quoted segment."""


class LLMAnalysisError(Exception):
    """Raised when LLM analysis or response validation fails."""


class LLMAnalysisService:
    """Analyze call transcripts using the Google Gemini API."""

    def __init__(
        self,
        api_key: str,
        model: str = DEFAULT_GEMINI_MODEL,
        temperature: float = 0.0,
        max_retries: int = 1,
    ) -> None:
        if genai is None or types is None:
            raise ImportError("google-genai is required to use LLMAnalysisService")
        self.client = genai.Client(api_key=api_key)
        self.model = model
        self.temperature = temperature
        self.max_retries = max_retries

    def analyze(self, transcript: str, transcript_segments: list[dict] | None = None) -> tuple[AnalysisResult, str]:
        """Analyze a transcript and return a validated result, retrying once on parse errors."""
        last_error: Exception | None = None

        for attempt in range(self.max_retries + 1):
            try:
                raw_response = self._call_llm(
                    transcript,
                    retry=attempt > 0,
                    transcript_segments=transcript_segments,
                )
                payload = self._parse_json_payload(raw_response)
                return AnalysisResult.model_validate(payload), raw_response
            except (LLMAnalysisError, json.JSONDecodeError, ValidationError) as exc:
                logger.exception("Gemini analysis failed", extra={"attempt": attempt + 1, "error": str(exc)})
                last_error = exc

        raise LLMAnalysisError(f"LLM analysis failed after retry: {last_error}")

    def summarize_text(self, text: str) -> str:
        """Summarize a transcript chunk for long-call handling."""
        prompt = (
            "Summarize the following sales call transcript chunk into a concise, useful summary "
            "that preserves important objections, compliance points, and next steps.\n\n"
            f"TRANSCRIPT CHUNK:\n{text}"
        )
        try:
            return self._call_llm(prompt, retry=False, transcript_segments=None)
        except Exception as exc:
            logger.exception("Gemini summarization failed", extra={"error": str(exc)})
            return text[:4000]
    
    def _redact_pii(self, transcript: str) -> str:
        """Redact common PII before sending transcripts to Gemini."""

        # Email addresses
        transcript = re.sub(
            r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
            "[EMAIL REDACTED]",
            transcript,
        )

        # Indian phone numbers (+91 optional)
        transcript = re.sub(
            r"\b(?:\+91[- ]?)?[6-9]\d{9}\b",
            "[PHONE REDACTED]",
            transcript,
        )

        # Aadhaar number (12 digits)
        transcript = re.sub(
            r"\b\d{4}\s?\d{4}\s?\d{4}\b",
            "[AADHAAR REDACTED]",
            transcript,
        )

        # PAN number
        transcript = re.sub(
            r"\b[A-Z]{5}[0-9]{4}[A-Z]\b",
            "[PAN REDACTED]",
            transcript,
        )

        # Basic credit/debit card number (13–16 digits)
        transcript = re.sub(
            r"\b(?:\d[ -]*?){13,16}\b",
            "[CARD REDACTED]",
            transcript,
        )

        return transcript

    def _build_user_prompt(self, transcript: str, transcript_segments: list[dict] | None, retry: bool) -> str:
        """Build the Gemini prompt with the full transcript and timestamped segments when available."""
        user_prompt = (
            "Analyze this sales call transcript.\n\n"
            f"TRANSCRIPT:\n{transcript}\n\n"
            "Respond with ONLY the JSON object."
        )

        if transcript_segments:
            user_prompt += "\n\nTIMESTAMPED TRANSCRIPT SEGMENTS:\n"
            for segment in transcript_segments:
                start = float(segment.get("start", 0.0) or 0.0)
                end = float(segment.get("end", start) or start)
                text = (segment.get("text") or "").strip()
                if not text:
                    continue
                user_prompt += f"\n[{self._format_timestamp(start)}] {text}"

        if retry:
            user_prompt += (
                "\n\nYour previous response was invalid. "
                "Return ONLY strict JSON matching the schema exactly."
            )

        return user_prompt

    def _format_timestamp(self, seconds: float) -> str:
        """Format seconds as mm:ss for prompts."""
        minutes, secs = divmod(int(seconds), 60)
        return f"{minutes:02d}:{secs:02d}"

    def _call_llm(self, transcript: str, retry: bool, transcript_segments: list[dict] | None = None) -> str:
        """Send the transcript to the LLM and return raw response text."""
        safe_transcript = self._redact_pii(transcript)

        user_prompt = self._build_user_prompt(safe_transcript,transcript_segments,retry)

        try:
            response = self.client.models.generate_content(
                model=self.model,
                contents=user_prompt,
                config=types.GenerateContentConfig(
                    temperature=self.temperature,
                    system_instruction=ANALYSIS_SYSTEM_PROMPT,
                    response_mime_type="application/json",
                    thinking_config=types.ThinkingConfig(thinking_budget=0),
                ),
            )
        except Exception as exc:
            raise LLMAnalysisError(f"Gemini API request failed: {exc}") from exc

        content = getattr(response, "text", None)
        if not content:
            raise LLMAnalysisError("Gemini returned an empty response.")
        return content.strip()

    def _parse_json_payload(self, raw_response: str) -> dict:
        """Extract and parse JSON from the LLM response."""
        cleaned = raw_response.strip()
        if cleaned.startswith("```"):
            cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
            cleaned = re.sub(r"\s*```$", "", cleaned)

        try:
            payload = json.loads(cleaned)
        except json.JSONDecodeError as exc:
            raise LLMAnalysisError(f"Invalid JSON from LLM: {exc}") from exc

        if not isinstance(payload, dict):
            raise LLMAnalysisError("LLM response JSON must be an object.")

        return payload
