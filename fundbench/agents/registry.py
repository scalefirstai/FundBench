"""Agent registry — maps model name patterns to adapter classes."""

from __future__ import annotations

import fnmatch
from typing import Any, Type

from fundbench.agents.base_agent import BaseAgent, UnknownModelError


# Default pattern → class mappings (lazy imports to avoid hard deps)
_REGISTRY: list[tuple[str, str, str]] = [
    # (glob pattern, module path, class name)
    ("claude-*", "fundbench.agents.claude_agent", "ClaudeAgent"),
    ("gpt-*", "fundbench.agents.openai_agent", "OpenAIAgent"),
    ("o1-*", "fundbench.agents.openai_agent", "OpenAIAgent"),
    ("o3-*", "fundbench.agents.openai_agent", "OpenAIAgent"),
]

# Custom registrations (take priority over defaults)
_CUSTOM_REGISTRY: list[tuple[str, Type[Any]]] = []


def register(pattern: str, cls: Type[Any]) -> None:
    """Register a custom agent adapter for model names matching *pattern*."""
    _CUSTOM_REGISTRY.insert(0, (pattern, cls))


def get_agent(model_name: str, **kwargs: Any) -> Any:
    """Return an agent instance for *model_name*.

    Checks custom registrations first, then built-in patterns.
    Raises ``UnknownModelError`` if no pattern matches.
    """
    # Check custom registrations first
    for pattern, cls in _CUSTOM_REGISTRY:
        if fnmatch.fnmatch(model_name, pattern):
            return cls(model=model_name, **kwargs)

    # Check built-in registry
    for pattern, module_path, class_name in _REGISTRY:
        if fnmatch.fnmatch(model_name, pattern):
            import importlib

            mod = importlib.import_module(module_path)
            cls = getattr(mod, class_name)
            return cls(model=model_name, **kwargs)

    raise UnknownModelError(
        f"No agent adapter registered for model '{model_name}'. "
        f"Register one with `registry.register(pattern, cls)`."
    )
