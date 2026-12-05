from __future__ import annotations

from app.agents.providers.groq import OpenAICompatProvider


class OpenRouterProvider(OpenAICompatProvider):
    base_url = "https://openrouter.ai/api/v1/chat/completions"

    def __init__(self, api_key: str, model: str = "meta-llama/llama-3.3-70b-instruct:free") -> None:
        super().__init__(
            api_key=api_key,
            model=model,
            provider_name="openrouter",
            extra_headers={"X-Title": "ClaimVerify HR Interviewer"},
        )
