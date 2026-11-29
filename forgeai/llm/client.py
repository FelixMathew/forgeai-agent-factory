"""Unified LLM client for Ollama and OpenAI-compatible open-model providers."""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from typing import Any, Optional, Type, TypeVar

import httpx
from pydantic import BaseModel, ValidationError

from forgeai.config import FactoryBudgetConfig, LLMConfig
from forgeai.llm.json_repair import extract_and_repair_json
from forgeai.schemas.models import BudgetState

T = TypeVar("T", bound=BaseModel)


class BudgetExceededError(RuntimeError):
    """Raised when token or wall-clock budget is exhausted."""


@dataclass
class LLMResponse:
    text: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    latency_seconds: float = 0.0
    model: str = ""
    raw: dict[str, Any] = field(default_factory=dict)


class LLMClient:
    """HTTP-based LLM client with budget tracking, retries, and JSON schema repair."""

    def __init__(
        self,
        config: Optional[LLMConfig] = None,
        budget: Optional[BudgetState] = None,
    ) -> None:
        self.config = config or LLMConfig()
        default_budget = FactoryBudgetConfig()
        self.budget = budget or BudgetState(
            max_tokens=default_budget.max_tokens,
            max_seconds=default_budget.max_seconds,
        )
        self._start_time = time.monotonic()

    def reset_timer(self) -> None:
        self._start_time = time.monotonic()

    def check_budget(self) -> None:
        self.budget.elapsed_seconds = round(time.monotonic() - self._start_time, 2)
        if self.budget.tokens_used >= self.budget.max_tokens:
            self.budget.stopped_reason = (
                f"Token budget reached ({self.budget.tokens_used}/{self.budget.max_tokens})."
            )
            raise BudgetExceededError(self.budget.stopped_reason)
        if self.budget.elapsed_seconds >= self.budget.max_seconds:
            self.budget.stopped_reason = (
                f"Time budget reached ({self.budget.elapsed_seconds:.1f}s/{self.budget.max_seconds:.1f}s)."
            )
            raise BudgetExceededError(self.budget.stopped_reason)

    def remaining_budget_fraction(self) -> float:
        self.budget.elapsed_seconds = round(time.monotonic() - self._start_time, 2)
        tok_frac = max(0.0, 1.0 - self.budget.tokens_used / max(1, self.budget.max_tokens))
        time_frac = max(0.0, 1.0 - self.budget.elapsed_seconds / max(1.0, self.budget.max_seconds))
        return min(tok_frac, time_frac)

    def _record_usage(self, resp: LLMResponse) -> None:
        self.budget.prompt_tokens += resp.prompt_tokens
        self.budget.completion_tokens += resp.completion_tokens
        self.budget.tokens_used += resp.total_tokens
        self.budget.llm_calls += 1
        self.budget.elapsed_seconds = round(time.monotonic() - self._start_time, 2)

    def health_check(self) -> tuple[bool, str]:
        """Check whether the configured LLM provider is reachable and has the target model."""
        valid, err_msg = self.config.validate()
        if not valid:
            return False, err_msg
        base = self.config.base_url.rstrip("/")
        try:
            with httpx.Client(timeout=8.0) as client:
                if self.config.provider == "ollama":
                    r = client.get(f"{base}/api/tags")
                    r.raise_for_status()
                    models = [m.get("name", "") for m in r.json().get("models", [])]
                    if not models:
                        return False, f"Ollama running at {base}, but no models are pulled yet."
                    target = self.config.model
                    matched = any(
                        m == target or (":" not in target and m.startswith(f"{target}:"))
                        for m in models
                    )
                    if not matched:
                        return False, f"Ollama running, model '{target}' not found. Available: {models}"
                    return True, f"Ollama ready at {base} with model '{self.config.model}'."
                else:
                    headers = {"Authorization": f"Bearer {self.config.api_key.strip()}"}
                    r = client.get(f"{base}/models", headers=headers)
                    if r.status_code < 400:
                        avail: list[str] = []
                        try:
                            data = r.json()
                            if isinstance(data, dict) and isinstance(data.get("data"), list):
                                avail = [
                                    str(m.get("id", "")).strip()
                                    for m in data["data"]
                                    if isinstance(m, dict) and m.get("id")
                                ]
                        except Exception:
                            avail = []
                        target = self.config.model.strip()
                        if avail and target not in avail:
                            return (
                                False,
                                f"Endpoint reachable at {base}, but model '{target}' was not found for this key. "
                                f"Available models: {', '.join(avail[:12])}",
                            )
                        return True, f"OpenAI-compatible endpoint reachable at {base} (model={target})."
                    return False, f"Endpoint returned HTTP {r.status_code}: {r.text[:250]}"
        except Exception as exc:
            return False, f"Cannot reach {self.config.provider} at {base}: {exc}"

    def chat(
        self,
        messages: list[dict[str, str]],
        model: Optional[str] = None,
        temperature: float = 0.1,
        max_tokens: int = 1200,
        json_mode: bool = False,
        enforce_budget: bool = True,
    ) -> LLMResponse:
        valid, err_msg = self.config.validate()
        if not valid:
            raise ValueError(f"Invalid LLM configuration: {err_msg}")
        if enforce_budget:
            self.check_budget()

        target_model = model or self.config.model
        last_err: Exception | None = None

        for attempt in range(self.config.max_retries + 1):
            t0 = time.monotonic()
            try:
                if self.config.provider == "ollama":
                    resp = self._call_ollama(messages, target_model, temperature, max_tokens, json_mode)
                else:
                    resp = self._call_openai_compat(messages, target_model, temperature, max_tokens, json_mode)
                resp.latency_seconds = round(time.monotonic() - t0, 3)
                self._record_usage(resp)
                return resp
            except BudgetExceededError:
                raise
            except httpx.HTTPStatusError as exc:
                body = ""
                if exc.response is not None:
                    try:
                        body = exc.response.text.strip()[:350]
                    except Exception:
                        body = ""
                last_err = RuntimeError(f"{exc} | body={body}") if body else exc
                status_code = exc.response.status_code if exc.response is not None else 500
                # Fail fast on non-transient client errors (auth, bad model/endpoint)
                if 400 <= status_code < 500 and status_code not in {408, 429}:
                    break
                if attempt < self.config.max_retries:
                    time.sleep(1.0 * (attempt + 1))
            except Exception as exc:
                last_err = exc
                if attempt < self.config.max_retries:
                    time.sleep(1.0 * (attempt + 1))

        raise RuntimeError(f"LLM call failed ({self.config.provider}/{target_model}): {last_err}")

    def _call_ollama(
        self,
        messages: list[dict[str, str]],
        model: str,
        temperature: float,
        max_tokens: int,
        json_mode: bool,
    ) -> LLMResponse:
        url = f"{self.config.base_url.rstrip('/')}/api/chat"
        payload: dict[str, Any] = {
            "model": model,
            "messages": messages,
            "stream": False,
            "keep_alive": "15m",
            "options": {
                "temperature": temperature,
                "num_ctx": self.config.num_ctx,
                "num_predict": max_tokens,
            },
        }
        if json_mode:
            payload["format"] = "json"

        with httpx.Client(timeout=self.config.timeout_seconds) as client:
            r = client.post(url, json=payload)
            r.raise_for_status()
            data = r.json()

        text = data.get("message", {}).get("content", "")
        prompt_toks = int(data.get("prompt_eval_count") or self._approx_tokens(messages))
        comp_toks = int(data.get("eval_count") or self._approx_tokens_str(text))
        return LLMResponse(
            text=text,
            prompt_tokens=prompt_toks,
            completion_tokens=comp_toks,
            total_tokens=prompt_toks + comp_toks,
            model=model,
            raw=data,
        )

    def _call_openai_compat(
        self,
        messages: list[dict[str, str]],
        model: str,
        temperature: float,
        max_tokens: int,
        json_mode: bool,
    ) -> LLMResponse:
        base = self.config.base_url.strip().rstrip("/")
        url = f"{base}/chat/completions" if not base.endswith("/chat/completions") else base
        headers = {
            "Authorization": f"Bearer {self.config.api_key.strip()}",
            "Content-Type": "application/json",
        }
        payload: dict[str, Any] = {
            "model": model.strip(),
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}

        with httpx.Client(timeout=self.config.timeout_seconds) as client:
            r = client.post(url, headers=headers, json=payload)
            if r.status_code == 400 and json_mode:
                # Some providers/models reject response_format; retry without it cleanly
                payload.pop("response_format", None)
                r = client.post(url, headers=headers, json=payload)
            r.raise_for_status()
            data = r.json()

        choice = (data.get("choices") or [{}])[0]
        text = choice.get("message", {}).get("content", "") or ""
        usage = data.get("usage") or {}
        prompt_toks = int(usage.get("prompt_tokens") or self._approx_tokens(messages))
        comp_toks = int(usage.get("completion_tokens") or self._approx_tokens_str(text))
        total_toks = int(usage.get("total_tokens") or (prompt_toks + comp_toks))
        return LLMResponse(
            text=text,
            prompt_tokens=prompt_toks,
            completion_tokens=comp_toks,
            total_tokens=total_toks,
            model=model,
            raw=data,
        )

    def chat_json(
        self,
        messages: list[dict[str, str]],
        schema_model: Optional[Type[T]] = None,
        model: Optional[str] = None,
        temperature: float = 0.05,
        max_tokens: int = 1400,
        repair_attempts: int = 2,
    ) -> tuple[Any, LLMResponse]:
        """Call the LLM expecting JSON, automatically repairing syntax or schema errors."""
        current_messages = list(messages)
        last_err: Exception | None = None
        last_resp: LLMResponse | None = None

        for attempt in range(repair_attempts + 1):
            resp = self.chat(
                current_messages,
                model=model,
                temperature=temperature,
                max_tokens=max_tokens,
                json_mode=True,
            )
            last_resp = resp
            try:
                parsed = extract_and_repair_json(resp.text)
                if schema_model is not None:
                    validated = schema_model.model_validate(parsed)
                    return validated, resp
                return parsed, resp
            except (ValueError, ValidationError, json.JSONDecodeError) as exc:
                last_err = exc
                if attempt < repair_attempts:
                    schema_hint = ""
                    if schema_model is not None:
                        schema_hint = f"\nRequired JSON keys: {list(schema_model.model_fields.keys())}"
                    current_messages = current_messages + [
                        {"role": "assistant", "content": resp.text[:1200]},
                        {
                            "role": "user",
                            "content": (
                                f"Your previous JSON was invalid or failed validation: {exc}."
                                f"{schema_hint}\nReturn ONLY valid JSON with no markdown or extra commentary."
                            ),
                        },
                    ]

        assert last_resp is not None
        raise ValueError(f"chat_json failed after {repair_attempts + 1} attempts: {last_err}")

    @staticmethod
    def _approx_tokens(messages: list[dict[str, str]]) -> int:
        return sum(max(1, len(m.get("content", "")) // 4) for m in messages)

    @staticmethod
    def _approx_tokens_str(text: str) -> int:
        return max(1, len(text) // 4)
