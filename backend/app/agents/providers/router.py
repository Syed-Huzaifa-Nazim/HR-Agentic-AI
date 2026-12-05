from __future__ import annotations

import json
import re
import time
from typing import Dict, List, Optional, Tuple

from pydantic import BaseModel
from pydantic import ValidationError as PydanticValidationError

from app.agents.providers.anthropic import AnthropicProvider
from app.agents.providers.base import AIProvider, AIResult, Msg
from app.agents.providers.fake import FakeAIProvider
from app.agents.providers.gemini import GeminiProvider
from app.agents.providers.groq import GroqProvider
from app.agents.providers.ollama import OllamaProvider
from app.agents.providers.openrouter import OpenRouterProvider
from app.core.config import Settings, get_settings
from app.core.errors import AIUnavailableError, RateLimitedError


def extract_json_object(raw: str) -> Dict:
    text = (raw or "").strip()
    # Strip markdown code fences if present
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    try:
        return json.loads(text)
    except Exception:
        m = re.search(r"\{.*\}", text, re.S)
        if m:
            return json.loads(m.group(0))
        raise


class CircuitBreakerState:
    def __init__(self, failure_threshold: int = 3, open_seconds: int = 60) -> None:
        self.failure_threshold = failure_threshold
        self.open_seconds = open_seconds
        self._failures: Dict[str, int] = {}
        self._open_until: Dict[str, float] = {}

    def is_open(self, key: str) -> bool:
        until = self._open_until.get(key)
        if until is None:
            return False
        if time.monotonic() >= until:
            self._open_until.pop(key, None)
            self._failures[key] = 0
            return False
        return True

    def record_success(self, key: str) -> None:
        self._failures[key] = 0
        self._open_until.pop(key, None)

    def record_failure(self, key: str) -> None:
        cnt = self._failures.get(key, 0) + 1
        self._failures[key] = cnt
        if cnt >= self.failure_threshold:
            self._open_until[key] = time.monotonic() + self.open_seconds

    def snapshot(self) -> Dict[str, str]:
        return {k: ("open" if self.is_open(k) else "closed") for k in set(self._failures) | set(self._open_until)}


_circuit_breaker = CircuitBreakerState()


class ProviderRouter:
    def __init__(self, settings: Optional[Settings] = None, custom_providers: Optional[Dict[str, Tuple[AIProvider, Optional[str]]]] = None) -> None:
        self.settings = settings or get_settings()
        self.breaker = _circuit_breaker
        self._custom = custom_providers

    def _build_registry(self) -> Dict[str, Tuple[AIProvider, Optional[str]]]:
        if self._custom is not None:
            return self._custom
        s = self.settings
        reg: Dict[str, Tuple[AIProvider, Optional[str]]] = {}
        if s.GEMINI_API_KEY:
            reg["gemini_flash"] = (GeminiProvider(s.GEMINI_API_KEY, "gemini-2.5-flash"), "gemini-2.5-flash")
        if s.GROQ_API_KEY:
            reg["groq_small"] = (GroqProvider(s.GROQ_API_KEY, "llama-3.1-8b-instant"), "llama-3.1-8b-instant")
            reg["groq_large"] = (GroqProvider(s.GROQ_API_KEY, "llama-3.3-70b-versatile"), "llama-3.3-70b-versatile")
        if s.OPENROUTER_API_KEY:
            reg["openrouter_free"] = (OpenRouterProvider(s.OPENROUTER_API_KEY), None)
        if s.ANTHROPIC_API_KEY:
            reg["anthropic"] = (AnthropicProvider(s.ANTHROPIC_API_KEY), None)
        if s.OLLAMA_BASE_URL:
            reg["ollama"] = (OllamaProvider(s.OLLAMA_BASE_URL), None)
        if s.AI_FAKE_PROVIDER:
            fake = FakeAIProvider()
            reg["fake"] = (fake, fake.default_model)
        return reg

    def available_provider_names(self) -> List[str]:
        return list(self._build_registry().keys())

    def run(
        self,
        *,
        task: str,
        system: str,
        messages: List[Msg],
        schema: type[BaseModel],
        max_output_tokens: int,
        temperature: float = 0.25,
        timeout_s: int = 20,
    ) -> AIResult:
        registry = self._build_registry()
        chain_keys = self.settings.provider_chain(task)
        if self.settings.AI_FAKE_PROVIDER and "fake" in registry and "fake" not in chain_keys:
            # In fake-provider mode without live keys, use fake cleanly as fallback or primary when no live keys exist
            has_live = any(k in registry for k in chain_keys)
            if not has_live:
                chain_keys = ["fake"]
            else:
                chain_keys = [*chain_keys, "fake"]

        last_err: Optional[Exception] = None
        for key in chain_keys:
            entry = registry.get(key)
            if not entry:
                continue
            provider, model_override = entry
            if self.breaker.is_open(key):
                continue

            for attempt in range(2):
                try:
                    res = provider.complete_json(
                        system=system,
                        messages=messages,
                        schema=schema,
                        max_output_tokens=max_output_tokens,
                        temperature=temperature,
                        timeout_s=timeout_s,
                        model_override=model_override,
                    )
                    validated = self._validate_or_repair(
                        provider=provider,
                        model_override=model_override,
                        res=res,
                        schema=schema,
                        max_output_tokens=max_output_tokens,
                        timeout_s=timeout_s,
                    )
                    self.breaker.record_success(key)
                    return validated
                except RateLimitedError as exc:
                    last_err = exc
                    self.breaker.record_failure(key)
                    break  # immediate skip on 429
                except (AIUnavailableError, PydanticValidationError, ValueError) as exc:
                    last_err = exc
                    if attempt == 0 and isinstance(exc, AIUnavailableError) and exc.code in {"AI_TIMEOUT", "AI_UPSTREAM", "AI_TRANSPORT"}:
                        continue  # 1 retry on timeout/5xx
                    self.breaker.record_failure(key)
                    break

        raise AIUnavailableError(
            "All configured AI providers are unavailable right now",
            details={"reason": str(last_err) if last_err else "no_providers_configured"},
        )

    def _validate_or_repair(
        self,
        *,
        provider: AIProvider,
        model_override: Optional[str],
        res: AIResult,
        schema: type[BaseModel],
        max_output_tokens: int,
        timeout_s: int,
    ) -> AIResult:
        try:
            payload = res.data if res.data else extract_json_object(res.raw_text)
            model_obj = schema.model_validate(payload)
            res.data = model_obj.model_dump()
            return res
        except Exception:
            # One repair retry with shorter instruction
            repair_res = provider.complete_json(
                system="Return ONLY valid JSON matching the schema. Fix syntax/fields.",
                messages=[{"role": "user", "content": f"Fix this JSON to match schema:\n{res.raw_text[:2000]}"}],
                schema=schema,
                max_output_tokens=max_output_tokens,
                temperature=0.1,
                timeout_s=timeout_s,
                model_override=model_override,
            )
            payload = repair_res.data if repair_res.data else extract_json_object(repair_res.raw_text)
            model_obj = schema.model_validate(payload)
            repair_res.data = model_obj.model_dump()
            return repair_res
