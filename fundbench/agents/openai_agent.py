"""OpenAI agent adapter using the OpenAI SDK."""

from __future__ import annotations

import os
import time
from typing import Any

from fundbench.agents.base_agent import AgentResponse, TokenUsage, UnknownModelError


class OpenAIAgent:
    """Agent adapter for OpenAI GPT models."""

    def __init__(self, model: str = "gpt-4o", api_key: str | None = None) -> None:
        self._model = model
        self._api_key = api_key or os.environ.get("OPENAI_API_KEY")
        if not self._api_key:
            raise UnknownModelError(
                "OpenAIAgent requires OPENAI_API_KEY environment variable"
            )
        import openai

        self._client = openai.AsyncOpenAI(api_key=self._api_key)

    async def run(self, prompt: str, *, max_tokens: int = 4096) -> AgentResponse:
        """Send *prompt* to OpenAI and return an AgentResponse."""
        t0 = time.monotonic()
        response = await self._client.chat.completions.create(
            model=self._model,
            max_tokens=max_tokens,
            messages=[{"role": "user", "content": prompt}],
        )
        elapsed = time.monotonic() - t0

        choice = response.choices[0]
        content = choice.message.content or ""

        tool_calls: list[dict[str, Any]] = []
        if choice.message.tool_calls:
            for tc in choice.message.tool_calls:
                tool_calls.append(
                    {"id": tc.id, "type": tc.type, "function": tc.function.model_dump()}
                )

        usage = TokenUsage(
            input_tokens=response.usage.prompt_tokens if response.usage else 0,
            output_tokens=response.usage.completion_tokens if response.usage else 0,
        )

        return AgentResponse(
            content=content,
            tool_calls=tool_calls,
            usage=usage,
            elapsed_seconds=elapsed,
        )
