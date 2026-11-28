"""Configuration and budget defaults for ForgeAI."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()


def _env_int(key: str, default: int) -> int:
    raw = os.getenv(key)
    if raw is None or not raw.strip():
        return default
    try:
        return int(raw.strip())
    except ValueError as exc:
        raise ValueError(f"Invalid integer environment variable {key}={raw!r}.") from exc


def _env_float(key: str, default: float) -> float:
    raw = os.getenv(key)
    if raw is None or not raw.strip():
        return default
    try:
        return float(raw.strip())
    except ValueError as exc:
        raise ValueError(f"Invalid numeric environment variable {key}={raw!r}.") from exc


@dataclass
class LLMConfig:
    """Configuration for LLM execution and Judge isolation."""

    provider: str = field(default_factory=lambda: os.getenv("FORGEAI_PROVIDER", "ollama"))
    base_url: str = field(default_factory=lambda: os.getenv("FORGEAI_BASE_URL", "http://localhost:11434"))
    model: str = field(default_factory=lambda: os.getenv("FORGEAI_MODEL", "qwen2.5:3b"))
    judge_model: str = field(default_factory=lambda: os.getenv("FORGEAI_JUDGE_MODEL", os.getenv("FORGEAI_MODEL", "qwen2.5:3b")))
    api_key: str = field(default_factory=lambda: os.getenv("FORGEAI_API_KEY", ""))
    timeout_seconds: float = 180.0
    max_retries: int = 2
    num_ctx: int = 4096

    def validate(self) -> tuple[bool, str]:
        """Validate provider, HTTP(S) base_url, model name, and required API credentials."""
        if self.provider not in {"ollama", "openai_compatible"}:
            return False, f"Unsupported provider '{self.provider}'. Use 'ollama' or 'openai_compatible'."
        base = self.base_url.strip()
        if not base.startswith(("http://", "https://")) or len(base) < 10:
            return False, f"Invalid base_url '{self.base_url}'. Expected an http:// or https:// URL."
        if not self.model.strip():
            return False, "Model name must not be empty."
        if self.provider == "openai_compatible" and (not self.api_key.strip() or self.api_key.strip() == "ollama"):
            return False, "FORGEAI_API_KEY / API Key is required when provider='openai_compatible'."
        return True, ""


@dataclass
class FactoryBudgetConfig:
    """Token, time, and optimization loop limits."""

    max_tokens: int = field(default_factory=lambda: _env_int("FORGEAI_MAX_TOKENS", 180000))
    max_seconds: float = field(default_factory=lambda: _env_float("FORGEAI_MAX_SECONDS", 900.0))
    max_iterations: int = 3
    min_gain_threshold: float = 0.015  # Stop early if optimization gain < 1.5%
    target_pass_rate: float = 0.92
    num_eval_cases: int = 22
    tournament_enabled: bool = True
    tournament_sample_size: int = 4  # Stratified subset (1 per category) for brisk prompt tournament

    def __post_init__(self) -> None:
        if self.max_tokens <= 0:
            raise ValueError(f"max_tokens must be positive (got {self.max_tokens}).")
        if self.max_seconds <= 0:
            raise ValueError(f"max_seconds must be positive (got {self.max_seconds}).")
        if not 1 <= self.max_iterations <= 3:
            raise ValueError(f"max_iterations must be between 1 and 3 (got {self.max_iterations}).")


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_RUNS_DIR = PROJECT_ROOT / "runs"
DEFAULT_DEMOS_DIR = PROJECT_ROOT / "demos"
