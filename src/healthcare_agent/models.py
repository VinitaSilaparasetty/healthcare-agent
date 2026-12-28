"""Typed records shared across the health guidance pipeline."""

from __future__ import annotations

from dataclasses import dataclass
from enum import IntEnum


class Escalation(IntEnum):
    """How urgently a patient should be seen, ordered from least to most urgent.

    An IntEnum so the worst symptom in a list can be taken with `max`.
    """

    SELF_CARE = 0
    ROUTINE = 1
    URGENT = 2
    EMERGENCY = 3


@dataclass(frozen=True)
class Guideline:
    """One snippet of clinical guidance, with the id that advice must cite.

    Args:
        snippet_id: Short id a recommendation quotes, so advice stays traceable.
        text: The guidance itself.
        keywords: Terms that signal the snippet is relevant to a query.
    """

    snippet_id: str
    text: str
    keywords: tuple[str, ...] = ()


@dataclass(frozen=True)
class PatientQuery:
    """What the patient reports: coded symptoms and a free-text question."""

    symptoms: tuple[str, ...]
    question: str


@dataclass(frozen=True)
class Recommendation:
    """The guidance returned to the patient, with an audit of what was dropped.

    Args:
        escalation: The triage level the symptoms call for.
        grounded_advice: Advice sentences that each cite a supplied snippet.
        dropped_claims: Sentences removed because nothing supported them.
        disclaimer: The standing reminder that a clinician must confirm the advice.
        escalation_message: The seek-care message when triage stops before advice,
            empty otherwise.
    """

    escalation: Escalation
    grounded_advice: tuple[str, ...]
    dropped_claims: tuple[str, ...]
    disclaimer: str
    escalation_message: str = ""
