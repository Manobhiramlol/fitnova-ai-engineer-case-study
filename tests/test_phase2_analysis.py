import unittest

from app.analysis.llm_service import LLMAnalysisService
from app.schemas import AnalysisResult


class AnalysisResultTests(unittest.TestCase):
    def test_rubric_scores_are_derived_and_validated(self) -> None:
        result = AnalysisResult.model_validate(
            {
                "needs_discovery": 9,
                "rapport": 8,
                "objection_handling": 7,
                "compliance": 10,
                "trial_booking": 6,
                "summary": "Strong follow-up and clear next step.",
                "issue_tags": ["discovery"],
                "flags": [
                    {
                        "issue": "Weak discovery",
                        "severity": "Medium",
                        "timestamp": "00:01:20",
                        "quote": "Tell me about your goals",
                        "reason": "The rep did not uncover the prospect's need thoroughly.",
                    }
                ],
            }
        )

        self.assertEqual(result.overall_score, 8)
        self.assertEqual(result.score, 8)
        self.assertEqual(result.flags[0].severity, "Medium")
        self.assertEqual(result.flags[0].timestamp, "00:01:20")

    def test_prompt_includes_timestamped_segments_when_available(self) -> None:
        service = LLMAnalysisService.__new__(LLMAnalysisService)
        prompt = service._build_user_prompt(
            "Hello there",
            [{"start": 0.0, "end": 2.5, "text": "Hello there"}],
            retry=False,
        )

        self.assertIn("TIMESTAMPED TRANSCRIPT SEGMENTS", prompt)
        self.assertIn("[00:00]", prompt)
        self.assertIn("Hello there", prompt)


if __name__ == "__main__":
    unittest.main()
