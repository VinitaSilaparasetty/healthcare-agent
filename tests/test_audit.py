from healthcare_agent.audit import AuditStore, record_from_recommendation
from healthcare_agent.models import Escalation, PatientQuery, Recommendation

QUERY = PatientQuery(symptoms=("mild_headache",), question="headache")
RECOMMENDATION = Recommendation(
    escalation=Escalation.ROUTINE,
    grounded_advice=("Rest and fluids help [G1].",),
    dropped_claims=("Take antibiotics.",),
    disclaimer="A clinician must confirm it.",
)


def test_record_captures_triage_level_and_both_claim_sets():
    entry = record_from_recommendation(RECOMMENDATION, QUERY, clock=lambda: "2026-12-29T00:00:00")
    assert entry.escalation == "ROUTINE"
    assert entry.advised_at == "2026-12-29T00:00:00"
    assert entry.grounded_advice == ("Rest and fluids help [G1].",)
    assert entry.dropped_claims == ("Take antibiotics.",)


def test_store_round_trips_a_recommendation(tmp_path):
    store = AuditStore(str(tmp_path / "trail.db"))
    store.record(record_from_recommendation(RECOMMENDATION, QUERY, clock=lambda: "t0"))
    stored = store.recent()
    assert len(stored) == 1
    assert stored[0].symptoms == ("mild_headache",)
    assert stored[0].grounded_advice == ("Rest and fluids help [G1].",)
    assert stored[0].dropped_claims == ("Take antibiotics.",)


def test_recent_returns_newest_first(tmp_path):
    store = AuditStore(str(tmp_path / "trail.db"))
    store.record(record_from_recommendation(RECOMMENDATION, QUERY, clock=lambda: "first"))
    store.record(record_from_recommendation(RECOMMENDATION, QUERY, clock=lambda: "second"))
    stored = store.recent()
    assert [entry.advised_at for entry in stored] == ["second", "first"]


def test_emergency_record_keeps_the_seek_care_message(tmp_path):
    emergency = Recommendation(
        escalation=Escalation.EMERGENCY,
        grounded_advice=(),
        dropped_claims=(),
        disclaimer="A clinician must confirm it.",
        escalation_message="Contact emergency services now.",
    )
    store = AuditStore(str(tmp_path / "trail.db"))
    store.record(record_from_recommendation(emergency, QUERY, clock=lambda: "t0"))
    stored = store.recent()
    assert stored[0].escalation == "EMERGENCY"
    assert stored[0].escalation_message == "Contact emergency services now."
