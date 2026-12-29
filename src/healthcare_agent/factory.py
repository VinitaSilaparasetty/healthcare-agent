"""Build the configured advisor, defaulting to offline and never to a paid API."""

from __future__ import annotations

from healthcare_agent.advisor import Advisor, FallbackAdvisor, LlmAdvisor, RuleBasedAdvisor
from healthcare_agent.config import Settings
from healthcare_agent.llm.ollama import OllamaChatClient, Transport

RULE = "rule"
OLLAMA = "ollama"


def build_advisor(settings: Settings, transport: Transport | None = None) -> Advisor:
    """Return the advisor named by settings.provider.

    "rule" is the offline, deterministic path. "ollama" drafts with a local
    model and falls back to the rule-based path when the model is unreachable.
    No provider here reaches a paid API, and an unknown name is refused rather
    than guessed.

    Args:
        settings: Runtime settings, including the provider name and model.
        transport: An optional transport for the Ollama client, injected by tests.
    """
    if settings.provider == RULE:
        return RuleBasedAdvisor()
    if settings.provider == OLLAMA:
        client = OllamaChatClient(
            base_url=settings.ollama_base_url,
            model=settings.model,
            timeout=settings.request_timeout,
            max_attempts=settings.max_attempts,
            backoff_seconds=settings.backoff_seconds,
            transport=transport,
        )
        return FallbackAdvisor(LlmAdvisor(client), RuleBasedAdvisor())
    raise ValueError(f"unknown provider {settings.provider!r}; use 'rule' or 'ollama'")
