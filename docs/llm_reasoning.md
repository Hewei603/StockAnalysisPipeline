# LLM Reasoning

The reasoning layer supports pluggable LLM backends.

## Default: MockDebateAdapter

The default adapter is `MockDebateAdapter` — a deterministic rule-based adapter
that requires no LLM or API keys.

## LLM interface

`src/reasoning_layer/llm_client.py` defines:
- `LLMClient` (ABC) — the base interface
- `FakeLLMClient` — returns deterministic JSON for testing
- `OpenAILLMClient` — wraps OpenAI API (requires `openai` package and `OPENAI_API_KEY`)

## EvidenceBoundAdapter

`src/reasoning_layer/evidence_bound_adapter.py` wraps any adapter and:
- Validates evidence citations
- Falls back to MockDebateAdapter on failure
- Forces NO_TRADE if no evidence exists

## TradingAgentsAdapter

Disabled by default (`TRADINGAGENTS_ENABLED=false`).
When enabled, still falls back to MockDebateAdapter in MVP because
TradingAgents requires live LLM keys and external data providers.

## Enabling OpenAI

```bash
pip install openai
export OPENAI_API_KEY=sk-...
# The LLM adapter is not wired by default — you must configure it explicitly
```
