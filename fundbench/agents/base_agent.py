"""BaseAgent Protocol and response types for FundBench agent adapters."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol, runtime_checkable


# ---------------------------------------------------------------------------
# Exceptions
# ---------------------------------------------------------------------------


class UnknownModelError(Exception):
    """Raised when a model name does not match any registered agent adapter."""


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------


@dataclass
class TokenUsage:
    """Token consumption for a single agent invocation."""

    input_tokens: int = 0
    output_tokens: int = 0

    @property
    def total_tokens(self) -> int:
        return self.input_tokens + self.output_tokens


@dataclass
class AgentResponse:
    """Structured response from an agent invocation."""

    content: str = ""
    tool_calls: list[dict[str, Any]] = field(default_factory=list)
    usage: TokenUsage = field(default_factory=TokenUsage)
    elapsed_seconds: float = 0.0


# ---------------------------------------------------------------------------
# BaseAgent Protocol
# ---------------------------------------------------------------------------


@runtime_checkable
class BaseAgent(Protocol):
    """Protocol that all FundBench agent adapters must satisfy."""

    async def run(self, prompt: str, *, max_tokens: int = 4096) -> AgentResponse:
        """Send *prompt* to the model and return a structured response.

        Parameters
        ----------
        prompt:
            The fully-rendered task prompt with injected data.
        max_tokens:
            Maximum tokens the model may generate.

        Returns
        -------
        AgentResponse
            Contains the model's text output, any tool calls, token usage,
            and wall-clock elapsed time.
        """
        ...
