"""Decide how urgently a patient should be seen, from their reported symptoms.

Triage runs before any guideline advice. A red-flag symptom escalates to
emergency whatever else is reported, because missing one is the costly error.
The symptom lists are a floor for a demo, not a validated clinical protocol.
"""

from __future__ import annotations

from collections.abc import Iterable

from healthcare_agent.models import Escalation

RED_FLAGS = frozenset(
    {"chest_pain", "difficulty_breathing", "stroke_signs", "severe_bleeding", "fainting"}
)
URGENT_SYMPTOMS = frozenset({"high_fever", "persistent_vomiting", "severe_pain", "dehydration"})
ROUTINE_SYMPTOMS = frozenset({"mild_rash", "sore_throat", "mild_headache", "cough"})


def _level_for(symptom: str) -> Escalation:
    """The escalation a single symptom calls for on its own."""
    if symptom in RED_FLAGS:
        return Escalation.EMERGENCY
    if symptom in URGENT_SYMPTOMS:
        return Escalation.URGENT
    if symptom in ROUTINE_SYMPTOMS:
        return Escalation.ROUTINE
    return Escalation.SELF_CARE


def triage(symptoms: Iterable[str]) -> Escalation:
    """The highest escalation any reported symptom calls for.

    No reported symptom means self-care: there is nothing to escalate.
    """
    return max((_level_for(symptom) for symptom in symptoms), default=Escalation.SELF_CARE)
