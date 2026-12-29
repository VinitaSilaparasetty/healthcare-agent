"""The agent step: draft advice for a query from the supplied guidelines.

Two implementations share one interface. `RuleBasedAdvisor` matches guideline
keywords to the query and is grounded by construction, so the pipeline and tests
run offline. `LlmAdvisor` asks a language model, and its output is still passed
through the grounding guardrail before anyone sees it.
"""

from __future__ import annotations

import logging
from collections.abc import Sequence
from typing import Protocol

from healthcare_agent.llm.errors import LlmError
from healthcare_agent.models import Guideline, PatientQuery

_LOGGER = logging.getLogger(__name__)


class Advisor(Protocol):
    """Drafts advice sentences for a query, each meant to cite a guideline."""

    def advise(self, query: PatientQuery, guidelines: Sequence[Guideline]) -> list[str]:
        """Return advice sentences for the query."""


class ChatClient(Protocol):
    """A language model that answers a single prompt, supplied by the caller."""

    def complete(self, prompt: str) -> str:
        """Return the model's reply to `prompt`."""


def _query_terms(query: PatientQuery) -> set[str]:
    """The words a guideline is matched against: symptoms and the question."""
    return {symptom.lower() for symptom in query.symptoms} | set(query.question.lower().split())


def _relevant(guideline: Guideline, terms: set[str]) -> bool:
    """True when any of the guideline's keywords appear in the query terms."""
    return any(keyword.lower() in terms for keyword in guideline.keywords)


class RuleBasedAdvisor:
    """Offline baseline: emit each matching guideline as one cited sentence."""

    def advise(self, query: PatientQuery, guidelines: Sequence[Guideline]) -> list[str]:
        """Return one cited sentence per guideline whose keywords match the query."""
        terms = _query_terms(query)
        return [
            f"{guideline.text.rstrip('.')} [{guideline.snippet_id}]."
            for guideline in guidelines
            if _relevant(guideline, terms)
        ]


def build_prompt(query: PatientQuery, guidelines: Sequence[Guideline]) -> str:
    """The instruction for the model: answer only from the snippets, and cite each."""
    snippets = "\n".join(f"[{item.snippet_id}] {item.text}" for item in guidelines)
    return (
        "Answer the patient's question using only the guideline snippets below. "
        "End every sentence with the '[id]' of the snippet it rests on. If the "
        "snippets do not cover the question, reply with nothing.\n\n"
        f"Question: {query.question}\n\nGuidelines:\n{snippets}"
    )


class LlmAdvisor:
    """Drafts advice with a language model behind the `ChatClient` interface."""

    def __init__(self, client: ChatClient) -> None:
        """Store the client the advice is requested from."""
        self._client = client

    def advise(self, query: PatientQuery, guidelines: Sequence[Guideline]) -> list[str]:
        """Ask the model for advice; grounding is enforced later in the pipeline."""
        reply = self._client.complete(build_prompt(query, guidelines))
        return [line.strip() for line in reply.splitlines() if line.strip()]


class FallbackAdvisor:
    """Try a primary advisor, falling back to a second one on any LlmError.

    The model path can time out or be unreachable; when it raises, the
    rule-based path still drafts advice, so a patient is never left with no
    answer because the model is down. Either way the pipeline still sends the
    draft through grounding, so the fallback cannot bypass the guardrail.
    """

    def __init__(self, primary: Advisor, fallback: Advisor) -> None:
        """Store the preferred advisor and the one used when it raises."""
        self._primary = primary
        self._fallback = fallback

    def advise(self, query: PatientQuery, guidelines: Sequence[Guideline]) -> list[str]:
        """Return the primary draft, or the fallback's when the primary raises."""
        try:
            return self._primary.advise(query, guidelines)
        except LlmError:
            _LOGGER.warning("model advisor failed; using rule-based fallback")
            return self._fallback.advise(query, guidelines)
