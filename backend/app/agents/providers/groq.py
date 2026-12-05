from __future__ import annotations

import json
import time
from typing import Any, Dict, List, Optional

import httpx
from pydantic import BaseModel

from app.agents.providers.base import AIProvider, AIResult, Msg
from app.core.errors import AIUnavailableError, RateLimitedError


class OpenAICompatProvider(AIProvider):
    """Shared base for Groq and OpenRouter OpenAI-compatible chat endpoints."""

    base_url: str = ""

    def __init__(self, api_key: str, model: str, provider_name: str, extra_headers: Optional[Dict[str, str]] = None) -> None:
        self.api_key = api_key
        self.default_model = model
        self.name = provider_name
        self.extra_headers = extra_headers or {}

    def complete_json(
        self,
        *,
        system: str,
        messages: List[Msg],
        schema: type[BaseModel],
        max_output_tokens: int,
        temperature: float,
        timeout_s: int,
        model_override: Optional[str] = None,
    ) -> AIResult:
        if not self.api_key:
            raise AIUnavailableError(f"{self.name} API key not configured")
        model = model_override or self.default_model
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json", **self.extra_headers}
        payload: Dict[str, Any] = {
            "model": model,
            "messages": [{"role": "system", "content": system}, *messages],
            "temperature": temperature,
            "max_tokens": max_output_tokens,
            "response_format": {"type": "json_object"},
        }
        start = time.perf_counter()
        try:
            with httpx.Client(timeout=timeout_s) as client:
                resp = client.post(self.base_url, headers=headers, json=payload)
        except httpx.TimeoutException as exc:
            raise AIUnavailableError(f"{self.name} request timed out", code="AI_TIMEOUT") from exc
        except httpx.HTTPError as exc:
            raise AIUnavailableError(f"{self.name} transport error", code="AI_TRANSPORT") from exc

        latency_ms = int((time.perf_counter() - start) * 1000)
        if resp.status_code == 429:
            raise RateLimitedError(f"{self.name} rate limit exceeded", code="AI_RATE_LIMITED")
        if resp.status_code >= 500:
            raise AIUnavailableError(f"{self.name} upstream error {resp.status_code}", code="AI_UPSTREAM")
        if resp.status_code >= 400:
            raise AIUnavailableError(f"{self.name} error {resp.status_code}", code="AI_BAD_REQUEST")

        body = resp.json()
        choices = body.get("choices") or []
        if not choices:
            raise AIUnavailableError(f"{self.name} returned empty choices", code="AI_EMPTY")
        raw_text = ((choices[0].get("message") or {}).get("content") or "").strip()
        usage = body.get("usage") or {}
        in_tok = usage.get("prompt_tokens")
        out_tok = usage.get("completion_tokens")
        parsed: Dict[str, Any] = {}
        try:
            parsed = json.loads(raw_text)
        except Exception:
            parsed = {}
        return AIResult(
            data=parsed,
            raw_text=raw_text,
            input_tokens=in_tok,
            output_tokens=out_tok,
            estimated=(in_tok is None or out_tok is None),
            model=model,
            latency_ms=latency_ms,
            provider=self.name,
        )


class GroqProvider(OpenAICompatProvider):
    base_url = "https://api.groq.com/openai/v1/chat/completions"

    def __init__(self, api_key: str, model: str = "llama-3.1-8b-instant") -> None:
        super().__init__(api_key=api_key, model=model, provider_name="groq")
