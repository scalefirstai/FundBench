"""Tests for agent registry and adapter types."""

from __future__ import annotations

import pytest

from fundbench.agents.base_agent import (
    AgentResponse,
    BaseAgent,
    TokenUsage,
    UnknownModelError,
)
from fundbench.agents.registry import get_agent, register, _CUSTOM_REGISTRY


# ---------------------------------------------------------------------------
# TokenUsage / AgentResponse
# ---------------------------------------------------------------------------


class TestTokenUsage:
    def test_total_tokens(self):
        u = TokenUsage(input_tokens=100, output_tokens=50)
        assert u.total_tokens == 150

    def test_defaults(self):
        u = TokenUsage()
        assert u.input_tokens == 0
        assert u.output_tokens == 0
        assert u.total_tokens == 0


class TestAgentResponse:
    def test_defaults(self):
        r = AgentResponse()
        assert r.content == ""
        assert r.tool_calls == []
        assert r.elapsed_seconds == 0.0

    def test_with_data(self):
        r = AgentResponse(
            content="answer",
            usage=TokenUsage(input_tokens=10, output_tokens=20),
            elapsed_seconds=1.5,
        )
        assert r.content == "answer"
        assert r.usage.total_tokens == 30


# ---------------------------------------------------------------------------
# Registry
# ---------------------------------------------------------------------------


class TestRegistry:
    def test_claude_pattern_matches(self):
        # Can't actually instantiate without API key, but we can test the pattern logic
        with pytest.raises(UnknownModelError, match="ANTHROPIC_API_KEY"):
            get_agent("claude-sonnet-4-20250514")

    def test_gpt_pattern_matches(self, monkeypatch):
        monkeypatch.delenv("OPENAI_API_KEY", raising=False)
        with pytest.raises(UnknownModelError, match="OPENAI_API_KEY"):
            get_agent("gpt-4o")

    def test_unknown_model_raises(self):
        with pytest.raises(UnknownModelError, match="No agent adapter"):
            get_agent("unknown-model-xyz")

    def test_custom_registration(self):
        class DummyAgent:
            def __init__(self, model: str = "", **kwargs):
                self.model = model

            async def run(self, prompt: str, *, max_tokens: int = 4096) -> AgentResponse:
                return AgentResponse(content="dummy")

        register("dummy-*", DummyAgent)
        agent = get_agent("dummy-v1")
        assert isinstance(agent, DummyAgent)
        assert agent.model == "dummy-v1"

        # Clean up
        _CUSTOM_REGISTRY.clear()

    def test_custom_takes_priority(self):
        class CustomClaude:
            def __init__(self, model: str = "", **kwargs):
                self.model = model

            async def run(self, prompt: str, *, max_tokens: int = 4096) -> AgentResponse:
                return AgentResponse(content="custom")

        register("claude-*", CustomClaude)
        agent = get_agent("claude-test-model")
        assert isinstance(agent, CustomClaude)

        # Clean up
        _CUSTOM_REGISTRY.clear()


# ---------------------------------------------------------------------------
# Protocol compliance
# ---------------------------------------------------------------------------


class TestBaseAgentProtocol:
    def test_claude_agent_is_protocol_compliant(self):
        from fundbench.agents.claude_agent import ClaudeAgent
        assert issubclass(ClaudeAgent, BaseAgent)

    def test_openai_agent_is_protocol_compliant(self):
        from fundbench.agents.openai_agent import OpenAIAgent
        assert issubclass(OpenAIAgent, BaseAgent)
