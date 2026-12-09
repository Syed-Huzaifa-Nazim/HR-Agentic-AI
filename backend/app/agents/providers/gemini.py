from __future__ import annotations

import json
import re
import time
from typing import Any, Dict, List, Optional

import httpx
from pydantic import BaseModel

from app.agents.providers.base import AIProvider, AIResult, Msg
from app.core.errors import AIUnavailableError, RateLimitedError

_FENCE_RE = re.compile(r"```(?:json|JSON)?\s*(.*?)```", re.S)


def parse_json_text(raw_text: str) -> Dict[str, Any]:
    """Best-effort extraction of a JSON object from model output.

    Handles plain JSON, markdown-fenced JSON (```json ... ```), a single-object array,
    and JSON surrounded by prose. Returns {} when nothing parseable is found so the router
    can run its validate-or-repair path instead of crashing.
    """
    text = (raw_text or "").strip()
    if not text:
        return {}

    candidates: List[str] = [text]
    fenced = _FENCE_RE.search(text)
    if fenced:
        candidates.insert(0, fenced.group(1).strip())
    else:
        # Unterminated fence (e.g. output cut off): drop just the opening marker.
        candidates.append(re.sub(r"^```(?:json|JSON)?\s*", "", text).strip())
    start, end = text.find("{"), text.rfind("}")
    if start != -1 and end > start:
        candidates.append(text[start : end + 1])

    for candidate in candidates:
        try:
            parsed = json.loads(candidate)
        except (ValueError, TypeError):
            continue
        if isinstance(parsed, dict):
            return parsed
        if isinstance(parsed, list) and len(parsed) == 1 and isinstance(parsed[0], dict):
            return parsed[0]
    return {}


class GeminiProvider(AIProvider):
    name = "gemini"
    default_model = "gemini-2.5-flash"

    def __init__(self, api_key: str, model: Optional[str] = None) -> None:
        self.api_key = api_key
        if model:
            self.default_model = model

    @staticmethod
    def _build_payload(
        *,
        system: str,
        messages: List[Msg],
        schema: type[BaseModel],
        max_output_tokens: int,
        temperature: float,
        with_schema: bool,
    ) -> Dict[str, Any]:
        contents = [
            {"role": "model" if m["role"] == "assistant" else "user", "parts": [{"text": m["content"]}]}
            for m in messages
        ]
        generation_config: Dict[str, Any] = {
            "temperature": temperature,
            "maxOutputTokens": max_output_tokens,
            "responseMimeType": "application/json",
        }
        if with_schema:
            # Structured output: Gemini constrains the reply to this JSON Schema.
            generation_config["responseJsonSchema"] = schema.model_json_schema()
        return {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": contents,
            "generationConfig": generation_config,
        }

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

        start = time.perf_counter()
        resp: Optional[httpx.Response] = None
        try:
            with httpx.Client(timeout=timeout_s) as client:
                for with_schema in (True, False):
                    payload = self._build_payload(
                        system=system,
                        messages=messages,
                        schema=schema,
                        max_output_tokens=max_output_tokens,
                        temperature=temperature,
                        with_schema=with_schema,
                    )
                    resp = client.post(url, json=payload)
                    # If the API rejects the schema (400), retry once with plain JSON mode.
                    if resp.status_code == 400 and with_schema:
                        continue
                    break
        except httpx.TimeoutException as exc:
            raise AIUnavailableError("Gemini request timed out", code="AI_TIMEOUT") from exc
        except httpx.HTTPError as exc:
            raise AIUnavailableError("Gemini transport error", code="AI_TRANSPORT") from exc

        latency_ms = int((time.perf_counter() - start) * 1000)
        if resp is None:
            raise AIUnavailableError("Gemini returned no response", code="AI_EMPTY")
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
        raw_text = "".join(p.get("text", "") for p in parts if not p.get("thought")).strip()
        usage = body.get("usageMetadata") or {}
        in_tok = usage.get("promptTokenCount")
        out_tok = usage.get("candidatesTokenCount")
        return AIResult(
            data=parse_json_text(raw_text),
            raw_text=raw_text,
            input_tokens=in_tok,
            output_tokens=out_tok,
            estimated=(in_tok is None or out_tok is None),
            model=model,
            latency_ms=latency_ms,
            provider=self.name,
        )
