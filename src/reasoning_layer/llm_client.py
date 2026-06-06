"""LLM client interface and implementations for Cyborg-Quant-Pipeline."""
from __future__ import annotations

import json
from abc import ABC, abstractmethod


class LLMClient(ABC):
    @abstractmethod
    def complete(self, prompt: str, system: str) -> str: ...


class FakeLLMClient(LLMClient):
    """Returns deterministic fake AIDebateSignal JSON for testing."""

    def complete(self, prompt: str, system: str) -> str:
        ticker = "UNKNOWN"
        # Try to extract ticker from prompt
        for word in prompt.split():
            word = word.strip(".,;:'\"()[]")
            if word.isupper() and 1 <= len(word) <= 5 and word.isalpha():
                ticker = word
                break
        fake_signal = {
            "ticker": ticker,
            "action": "WATCH",
            "confidence": 0.55,
            "time_horizon": "2-4周",
            "bull_case": ["FakeLLM: 存在潜在上行机会"],
            "bear_case": ["FakeLLM: 不确定性较高，建议观望"],
            "key_catalysts": ["FakeLLM: 等待催化剂"],
            "invalidation_conditions": ["FakeLLM: 若基本面恶化"],
            "debate_log": [
                {
                    "round_index": 1,
                    "bull_argument": "FakeLLM Bull: 基本面中性偏正",
                    "bear_argument": "FakeLLM Bear: 宏观不确定性高",
                    "judge_comment": "FakeLLM Judge: 建议观望",
                }
            ],
            "raw_ai_notional": 0.0,
            "data_mode": "MOCK",
            "evidence_ids": [],
        }
        return json.dumps(fake_signal, ensure_ascii=False)


class OpenAILLMClient(LLMClient):
    """OpenAI-backed LLM client. Requires openai package and OPENAI_API_KEY."""

    def __init__(self, model: str = "gpt-4o-mini") -> None:
        self.model = model
        try:
            import openai
            self._openai = openai
        except ImportError as e:
            raise ImportError("openai package required for OpenAILLMClient") from e

    def complete(self, prompt: str, system: str) -> str:
        client = self._openai.OpenAI()
        response = client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
            temperature=0.2,
        )
        return response.choices[0].message.content or ""
