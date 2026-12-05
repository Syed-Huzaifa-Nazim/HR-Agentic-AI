from __future__ import annotations

import json
import time
from typing import Any, Dict, List, Optional

import httpx
from pydantic import BaseModel

from app.agents.providers.base import AIProvider, AIResult, Msg
from app.core.errors import AIUnavailableError, RateLimitedError


class GeminiProvider(AIProvider):
    name = "gemini"
    default_model = "gemini-2.5-flash"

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
            raise AIUnavailableError("Gemini API key not configured")
        model = model_override or self.default_model
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={self.api_key}"
        contents = [
            {"role": "model" if m["role"] == "assistant" else "user", "parts": [{"text": m["content"]}]}
            for m in messages
        ]
        payload: Dict[str, Any] = {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": contents,
            "generationConfig": {
                "temperature": temperature,
                "maxOutputTokens": max_output_tokens,
                "responseMimeType": "application/json",
            },
        }
        start = time.perf_counter()
        try:
            with httpx.Client(timeout=timeout_s) as client:
                resp = client.post(url, json=payload)
        except httpx.TimeoutException as exc:
            raise AIUnavailableError("Gemini request timed out", code="AI_TIMEOUT") from exc
        except httpx.HTTPError as exc:
            raise AIUnavailableError("Gemini transport error", code="AI_TRANSPORT") from exc

        latency_ms = int((time.perf_counter() - start) * 1000)
        if resp.status_code == 429:
            raise RateLimitedError("Gemini rate limit exceeded", code="AI_RATE_LIMITED")
        if resp.status_code >= 500:
            raise AIUnavailableError(f"Gemini upstream error {resp.status_code}", code="AI_UPSTREAM")
        if resp.status_code >= 400:
            raise AIUnavailableError(f"Gemini client error {resp.status_code}", code="AI_BAD_REQUEST")

        body = resp.json()
        candidates = body.get("candidates") or []
        if not candidates:
            raise AIUnavailableError("Gemini returned empty candidates", code="AI_EMPTY")
        parts = (candidates[0].get("content") or {}).get("parts") or []
        raw_text = "".join(p.get("text", "") for p in parts).strip()
        usage = body.get("usageMetadata") or {}
        in_tok = usage.get("promptTokenCount")
        out_tok = usage.get("candidatesTokenCount")
        return AIResult(
            data=json.loads(raw_text) if raw_text.startswith("{") else {},
            raw_text=raw_text,
            input_tokens=in_tok,
            output_tokens=out_tok,
            estimated=(in_tok is None or out_tok is None),
            model=model,
            latency_ms=latency_ms,
            provider=self.name,
        )
