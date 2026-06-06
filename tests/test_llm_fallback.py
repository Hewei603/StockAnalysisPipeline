"""Tests for FakeLLMClient, output parser, and LLM fallback behavior."""
from __future__ import annotations

import json
import pytest
from src.reasoning_layer.llm_client import FakeLLMClient


def test_fake_llm_client_returns_valid_json():
    client = FakeLLMClient()
    result = client.complete("Analyze TSLA", "You are an analyst")
    data = json.loads(result)
    assert "action" in data
    assert "confidence" in data
    assert "ticker" in data


def test_fake_llm_client_deterministic():
    client = FakeLLMClient()
    r1 = client.complete("Analyze NVDA stock", "system")
    r2 = client.complete("Analyze NVDA stock", "system")
    assert r1 == r2


def test_output_parser_valid_json():
    from src.reasoning_layer.output_parser import parse_llm_output
    from src.schemas import DataMode, TradeAction
    raw = json.dumps({
        "ticker": "TSLA",
        "action": "WATCH",
        "confidence": 0.6,
        "time_horizon": "2-4周",
        "bull_case": ["上行机会"],
        "bear_case": ["风险较高"],
        "key_catalysts": ["等待催化剂"],
        "invalidation_conditions": ["若基本面恶化"],
        "debate_log": [{"round_index": 1, "bull_argument": "bull", "bear_argument": "bear", "judge_comment": "ok"}],
        "raw_ai_notional": 1000.0,
        "data_mode": "MOCK",
        "evidence_ids": [],
    })
    signal = parse_llm_output(raw, "TSLA", DataMode.MOCK)
    assert signal is not None
    assert signal.ticker == "TSLA"
    assert signal.action == TradeAction.WATCH
    assert signal.data_mode == DataMode.MOCK  # uses packet's data_mode


def test_output_parser_invalid_json_returns_none():
    from src.reasoning_layer.output_parser import parse_llm_output
    from src.schemas import DataMode
    signal = parse_llm_output("not json at all {{{", "TSLA", DataMode.MOCK)
    assert signal is None


def test_output_parser_unknown_action_defaults_to_no_trade():
    from src.reasoning_layer.output_parser import parse_llm_output
    from src.schemas import DataMode, TradeAction
    raw = json.dumps({
        "ticker": "TSLA",
        "action": "INVALID_ACTION_XYZ",
        "confidence": 0.5,
        "time_horizon": "2w",
        "bull_case": [],
        "bear_case": [],
        "key_catalysts": [],
        "invalidation_conditions": [],
        "debate_log": [],
        "raw_ai_notional": 0.0,
        "data_mode": "MOCK",
        "evidence_ids": [],
    })
    signal = parse_llm_output(raw, "TSLA", DataMode.MOCK)
    assert signal is not None
    assert signal.action == TradeAction.NO_TRADE


def test_output_parser_strips_markdown_fences():
    from src.reasoning_layer.output_parser import parse_llm_output
    from src.schemas import DataMode
    payload = {
        "ticker": "AAPL",
        "action": "HOLD",
        "confidence": 0.7,
        "time_horizon": "2w",
        "bull_case": [],
        "bear_case": [],
        "key_catalysts": [],
        "invalidation_conditions": [],
        "debate_log": [],
        "raw_ai_notional": 0.0,
        "data_mode": "MOCK",
        "evidence_ids": [],
    }
    raw = "```json\n" + json.dumps(payload) + "\n```"
    signal = parse_llm_output(raw, "AAPL", DataMode.MOCK)
    assert signal is not None
    assert signal.ticker == "AAPL"
