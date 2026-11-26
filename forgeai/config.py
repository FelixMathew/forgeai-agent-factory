"""Configuration and budget defaults for ForgeAI."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()


@dataclass
class LLMConfig:
    """Configuration for LLM execution and Judge isolation."""

    provider: str = field(default_factory=lambda: os.getenv("FORGEAI_PROVIDER", "ollama"))
    base_url: str = field(default_factory=lambda: os.getenv("FORGEAI_BASE_URL", "http://localhost:11434"))
    model: str = field(default_factory=lambda: os.getenv("FORGEAI_MODEL", "qwen2.5:3b"))
    judge_model: str = field(default_factory=lambda: os.getenv("FORGEAI_JUDGE_MODEL", os.getenv("FORGEAI_MODEL", "qwen2.5:3b")))
    api_key: str = field(default_factory=lambda: os.getenv("FORGEAI_API_KEY", "ollama"))
    timeout_seconds: float = 180.0
    max_retries: int = 2
    num_ctx: int = 4096


@dataclass
class FactoryBudgetConfig:
    """Token, time, and optimization loop limits."""

    max_tokens: int = field(default_factory=lambda: int(os.getenv("FORGEAI_MAX_TOKENS", "350000")))
    max_seconds: float = field(default_factory=lambda: float(os.getenv("FORGEAI_MAX_SECONDS", "1800")))
    max_iterations: int = 3
    min_gain_threshold: float = 0.015  # Stop early if optimization gain < 1.5%
    target_pass_rate: float = 0.92
    num_eval_cases: int = 22
    tournament_enabled: bool = True
    tournament_sample_size: int = 4  # Stratified subset (1 per category) for brisk prompt tournament


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_RUNS_DIR = PROJECT_ROOT / "runs"
DEFAULT_DEMOS_DIR = PROJECT_ROOT / "demos"
