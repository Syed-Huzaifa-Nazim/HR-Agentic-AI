from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, TypedDict

from pydantic import BaseModel


class Msg(TypedDict):
    role: str
    content: str


@dataclass
class AIResult:
    data: Dict[str, Any]
    raw_text: str
    input_tokens: Optional[int]
    output_tokens: Optional[int]
    estimated: bool
    model: str
    latency_ms: int
    provider: str


class AIProvider(ABC):
    name: str
    default_model: str

    @abstractmethod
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
        ...

    def count_tokens(self, text: str) -> Optional[int]:
        return None
