from fakes import FailingClient, RecordingClient

from healthcare_agent.advisor import FallbackAdvisor, LlmAdvisor, RuleBasedAdvisor
from healthcare_agent.audit import AuditStore
from healthcare_agent.models import Escalation, Guideline, PatientQuery
from healthcare_agent.service import advise_and_record

GUIDELINES = (Guideline("G1", "Rest and fluids help a mild headache", ("headache",)),)


def test_records_the_recommendation_it_returns(tmp_path):
    store = AuditStore(str(tmp_path / "trail.db"))
    query = PatientQuery(symptoms=("mild_headache",), question="headache")
    recommendation = advise_and_record(query, GUIDELINES, RuleBasedAdvisor(), store)
    stored = store.recent()
    assert len(stored) == 1
    assert stored[0].grounded_advice == recommendation.grounded_advice


def test_emergency_query_never_calls_the_model(tmp_path):
    client = RecordingClient(reply="Take antibiotics [G1].")
    advisor = FallbackAdvisor(LlmAdvisor(client), RuleBasedAdvisor())
    store = AuditStore(str(tmp_path / "trail.db"))
    query = PatientQuery(symptoms=("chest_pain",), question="chest hurts")
    recommendation = advise_and_record(query, GUIDELINES, advisor, store)
    assert recommendation.escalation is Escalation.EMERGENCY
    assert client.calls == 0
    assert store.recent()[0].escalation == "EMERGENCY"


def test_model_output_still_passes_through_grounding(tmp_path):
    advisor = FallbackAdvisor(LlmAdvisor(FailingClient()), RuleBasedAdvisor())
    store = AuditStore(str(tmp_path / "trail.db"))
    query = PatientQuery(symptoms=("mild_headache",), question="headache")
    recommendation = advise_and_record(query, GUIDELINES, advisor, store)
    assert any("[G1]" in sentence for sentence in recommendation.grounded_advice)
    assert recommendation.dropped_claims == ()
