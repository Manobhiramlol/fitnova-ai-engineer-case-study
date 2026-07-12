"""Generate a short synthetic sales call WAV for local testing."""

from pathlib import Path

SAMPLE_SCRIPT = (
    "Hi, this is Alex from FitNova. Thanks for taking my call today. "
    "I wanted to learn about your fitness goals and see if our coaching program "
    "might be a good fit. What are you hoping to achieve in the next few months?"
)


def generate_sample_audio(output_path: Path) -> None:
    """Create a short WAV file using offline text-to-speech."""
    try:
        import pyttsx3
    except ImportError as exc:
        raise SystemExit(
            "pyttsx3 is required. Install dependencies with: pip install -r requirements.txt"
        ) from exc

    output_path.parent.mkdir(parents=True, exist_ok=True)

    engine = pyttsx3.init()
    engine.setProperty("rate", 165)
    engine.save_to_file(SAMPLE_SCRIPT, str(output_path))
    engine.runAndWait()

    if not output_path.exists() or output_path.stat().st_size == 0:
        raise RuntimeError(f"Failed to generate audio at {output_path}")

    print(f"Sample call audio created: {output_path}")


if __name__ == "__main__":
    project_root = Path(__file__).resolve().parent.parent
    generate_sample_audio(project_root / "data" / "sample_call.wav")
