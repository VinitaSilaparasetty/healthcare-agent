"""Run the full guidance flow: triage first, then grounded advice."""

from __future__ import annotations

from collections.abc import Sequence

from healthcare_agent.advisor import Advisor
from healthcare_agent.grounding import split_grounded
from healthcare_agent.models import Escalation, Guideline, PatientQuery, Recommendation
from healthcare_agent.triage import triage

EMERGENCY_ADVICE = "Your symptoms may need emergency care. Contact emergency services now."
URGENT_ADVICE = (
    "Your symptoms should be seen by a clinician today. "
    "Contact your doctor or an urgent care service."
)
DISCLAIMER = (
    "This is general information grounded in the supplied guidelines, not a diagnosis. "
    "A clinician must confirm it."
)


def _escalation_message(level: Escalation) -> str:
    """The safety message for a level that needs care before any self-help advice."""
    return EMERGENCY_ADVICE if level is Escalation.EMERGENCY else URGENT_ADVICE


def advise(
    query: PatientQuery, guidelines: Sequence[Guideline], advisor: Advisor
) -> Recommendation:
    """Triage the symptoms, then return grounded advice unless care is needed first.

    A level of urgent or above stops before any guideline advice: the only safe
    output is to seek care. Otherwise every drafted sentence must cite a supplied
    snippet, and any that does not is dropped and recorded.
    """
    level = triage(query.symptoms)
    if level >= Escalation.URGENT:
        return Recommendation(level, (), (), DISCLAIMER, _escalation_message(level))

    allowed_ids = {guideline.snippet_id for guideline in guidelines}
    grounded, dropped = split_grounded(advisor.advise(query, guidelines), allowed_ids)
    return Recommendation(level, tuple(grounded), tuple(dropped), DISCLAIMER)
