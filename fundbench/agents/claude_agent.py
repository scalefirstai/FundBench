"""Claude agent adapter using the Anthropic SDK."""

from __future__ import annotations

import os
import time
from typing import Any

from fundbench.agents.base_agent import AgentResponse, TokenUsage, UnknownModelError


class ClaudeAgent:
    """Agent adapter for Anthropic Claude models."""

    def __init__(self, model: str = "claude-sonnet-4-20250514", api_key: str | None = None) -> None:
        self._model = model
        self._api_key = api_key or os.environ.get("ANTHROPIC_API_KEY")
        if not self._api_key:
            raise UnknownModelError(
                "ClaudeAgent requires ANTHROPIC_API_KEY environment variable"
            )
        import anthropic

        self._client = anthropic.AsyncAnthropic(api_key=self._api_key)

    async def run(self, prompt: str, *, max_tokens: int = 4096) -> AgentResponse:
        """Send *prompt* to Claude and return an AgentResponse."""
        t0 = time.monotonic()
        response = await self._client.messages.create(
            model=self._model,
            max_tokens=max_tokens,
            messages=[{"role": "user", "content": prompt}],
        )
        elapsed = time.monotonic() - t0

        content = ""
        tool_calls: list[dict[str, Any]] = []
        for block in response.content:
            if block.type == "text":
                content += block.text
            elif block.type == "tool_use":
                tool_calls.append(
                    {"id": block.id, "name": block.name, "input": block.input}
                )

        usage = TokenUsage(
            input_tokens=response.usage.input_tokens,
            output_tokens=response.usage.output_tokens,
        )

        return AgentResponse(
            content=content,
            tool_calls=tool_calls,
            usage=usage,
            elapsed_seconds=elapsed,
        )
