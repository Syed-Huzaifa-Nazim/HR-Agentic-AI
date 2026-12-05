from __future__ import annotations

import json
import time
from typing import List, Optional

import httpx
from pydantic import BaseModel

from app.agents.providers.base import AIProvider, AIResult, Msg
from app.core.errors import AIUnavailableError, RateLimitedError


class AnthropicProvider(AIProvider):
    name = "anthropic"
    default_model = "claude-3-5-haiku-latest"

    def __init__(self, api_key: str, model: Optional[str] = None) -> None:
        self.api_key = api_key
        if model:
            self.default_model = model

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
            raise AIUnavailableError("Anthropic API key not configured")
        model = model_override or self.default_model
        headers = {
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        }
        payload = {
            "model": model,
            "system": system,
            "messages": messages,
            "max_tokens": max_output_tokens,
            "temperature": temperature,
        }
        start = time.perf_counter()
        try:
            with httpx.Client(timeout=timeout_s) as client:
                resp = client.post("https://api.anthropic.com/v1/messages", headers=headers, json=payload)
        except httpx.TimeoutException as exc:
            raise AIUnavailableError("Anthropic request timed out", code="AI_TIMEOUT") from exc
        except httpx.HTTPError as exc:
            raise AIUnavailableError("Anthropic transport error", code="AI_TRANSPORT") from exc

        latency_ms = int((time.perf_counter() - start) * 1000)
        if resp.status_code == 429:
            raise RateLimitedError("Anthropic rate limit exceeded", code="AI_RATE_LIMITED")
        if resp.status_code >= 500:
            raise AIUnavailableError(f"Anthropic error {resp.status_code}", code="AI_UPSTREAM")
        if resp.status_code >= 400:
            raise AIUnavailableError(f"Anthropic error {resp.status_code}", code="AI_BAD_REQUEST")

        body = resp.json()
        blocks = body.get("content") or []
        raw_text = "".join(b.get("text", "") for b in blocks if b.get("type") == "text").strip()
        usage = body.get("usage") or {}
        in_tok = usage.get("input_tokens")
        out_tok = usage.get("output_tokens")
        parsed = {}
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
