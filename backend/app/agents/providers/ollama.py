from __future__ import annotations

import json
import time
from typing import List, Optional

import httpx
from pydantic import BaseModel

from app.agents.providers.base import AIProvider, AIResult, Msg
from app.core.errors import AIUnavailableError


class OllamaProvider(AIProvider):
    name = "ollama"
    default_model = "llama3.1:8b"

    def __init__(self, base_url: str, model: Optional[str] = None) -> None:
        self.base_url = base_url.rstrip("/")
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
        if not self.base_url:
            raise AIUnavailableError("Ollama base URL not configured")
        model = model_override or self.default_model
        payload = {
            "model": model,
            "messages": [{"role": "system", "content": system}, *messages],
            "format": "json",
            "stream": False,
            "options": {"temperature": temperature, "num_predict": max_output_tokens},
        }
        start = time.perf_counter()
        try:
            with httpx.Client(timeout=timeout_s) as client:
                resp = client.post(f"{self.base_url}/api/chat", json=payload)
        except httpx.HTTPError as exc:
            raise AIUnavailableError("Ollama connection failed", code="AI_TRANSPORT") from exc

        latency_ms = int((time.perf_counter() - start) * 1000)
        if resp.status_code >= 400:
            raise AIUnavailableError(f"Ollama error {resp.status_code}", code="AI_UPSTREAM")

        body = resp.json()
        raw_text = ((body.get("message") or {}).get("content") or "").strip()
        in_tok = body.get("prompt_eval_count")
        out_tok = body.get("eval_count")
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
