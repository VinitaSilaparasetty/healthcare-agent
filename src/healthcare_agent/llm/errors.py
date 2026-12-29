"""Errors a language-model provider can raise, so callers catch one base type.

The fallback advisor catches LlmError and drafts advice with the deterministic
RuleBasedAdvisor, so a model failure never leaves a patient with no answer and
never bypasses the grounding guardrail.
"""

from __future__ import annotations


class LlmError(RuntimeError):
    """A language-model call could not produce a usable answer."""


class LlmTimeoutError(LlmError):
    """The model did not answer within the configured time budget."""


class LlmUnavailableError(LlmError):
    """The model could not be reached, or returned an unusable response."""
