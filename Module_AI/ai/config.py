"""Load Gemini configuration and shared generation limits from environment."""
import os
from dataclasses import dataclass, field
from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    gemini_api_key: str = field(
        default_factory=lambda: os.getenv("GEMINI_API_KEY", "")
    )
    gemini_model: str = field(
        default_factory=lambda: os.getenv("GEMINI_MODEL") or "gemini-3.5-flash-lite"
    )

    # ── Shared limits ─────────────────────────────────────────────────────────
    max_input_tokens: int = field(
        default_factory=lambda: min(int(os.getenv("MAX_INPUT_TOKENS", "6000")), 6000)
    )
    max_output_tokens: int = field(
        default_factory=lambda: min(int(os.getenv("MAX_OUTPUT_TOKENS", "900")), 900)
    )
    timeout_seconds: float = field(
        default_factory=lambda: float(os.getenv("AI_TIMEOUT_SECONDS", "20.0"))
    )

settings = Settings()
