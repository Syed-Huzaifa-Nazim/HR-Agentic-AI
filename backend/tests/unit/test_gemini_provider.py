from __future__ import annotations

import httpx
import pytest

from app.agents.providers import gemini as gemini_mod
from app.agents.providers.gemini import GeminiProvider, parse_json_text
from app.schemas.ai.jd import JDAnalysisOutput


@pytest.mark.parametrize(
    "raw",
    [
        '{"a": 1}',
        '```json\n{"a": 1}\n```',
        '```\n{"a": 1}\n```',
        'Here you go:\n```json\n{"a": 1}\n```\nHope that helps',
        '[{"a": 1}]',
        'Sure! {"a": 1} done',
        '```json\n{"a": 1}',
    ],
)
def test_parse_json_text_variants(raw):
    assert parse_json_text(raw) == {"a": 1}


@pytest.mark.parametrize("raw", ["", "not json at all", "```json\n{broken\n```", "[1, 2]"])
def test_parse_json_text_safe_fallback(raw):
    assert parse_json_text(raw) == {}


class _FakeClient:
    calls: list = []
    responses: list = []

    def __init__(self, *args, **kwargs):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def post(self, url, json=None):
        _FakeClient.calls.append(json)
        return _FakeClient.responses.pop(0)


def _resp(status, text=""):
    body = {"candidates": [{"content": {"parts": [{"text": text}]}}], "usageMetadata": {"promptTokenCount": 3, "candidatesTokenCount": 4}}
    return httpx.Response(status, json=body)


def _run(monkeypatch, responses):
    _FakeClient.calls, _FakeClient.responses = [], list(responses)
    monkeypatch.setattr(gemini_mod.httpx, "Client", _FakeClient)
    return GeminiProvider(api_key="k").complete_json(
        system="s",
        messages=[{"role": "user", "content": "hi"}],
        schema=JDAnalysisOutput,
        max_output_tokens=100,
        temperature=0.2,
        timeout_s=5,
    )


def test_fenced_json_is_parsed_and_schema_sent(monkeypatch):
    res = _run(monkeypatch, [_resp(200, '```json\n{"required_skills": ["Python"]}\n```')])
    assert res.data == {"required_skills": ["Python"]}
    gen = _FakeClient.calls[0]["generationConfig"]
    assert gen["responseMimeType"] == "application/json"
    assert "properties" in gen["responseJsonSchema"]


def test_schema_rejected_falls_back_to_plain_json_mode(monkeypatch):
    res = _run(monkeypatch, [httpx.Response(400, json={"error": "bad schema"}), _resp(200, '{"required_skills": []}')])
    assert res.data == {"required_skills": []}
    assert len(_FakeClient.calls) == 2
    assert "responseJsonSchema" in _FakeClient.calls[0]["generationConfig"]
    assert "responseJsonSchema" not in _FakeClient.calls[1]["generationConfig"]
