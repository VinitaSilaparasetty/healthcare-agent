"""Produce a recommendation and persist it to the audit trail.

This ties the guarantees together in one place the CLI and the API both call:
triage and grounding run in the pipeline, and the decision that results, kept
and dropped sentences alike, is written to the audit store exactly as returned.
"""

from __future__ import annotations

from collections.abc import Sequence

from healthcare_agent.advisor import Advisor
from healthcare_agent.audit import AuditStore, record_from_recommendation
from healthcare_agent.models import Guideline, PatientQuery, Recommendation
from healthcare_agent.pipeline import advise


def advise_and_record(
    query: PatientQuery, guidelines: Sequence[Guideline], advisor: Advisor, store: AuditStore
) -> Recommendation:
    """Run the guidance pipeline, write the decision to `store`, return it."""
    recommendation = advise(query, guidelines, advisor)
    store.record(record_from_recommendation(recommendation, query))
    return recommendation
