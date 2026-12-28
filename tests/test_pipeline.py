from healthcare_agent.advisor import LlmAdvisor, RuleBasedAdvisor
from healthcare_agent.models import Escalation, Guideline, PatientQuery
from healthcare_agent.pipeline import DISCLAIMER, advise

GUIDELINES = (Guideline("G1", "Rest and fluids help a mild headache", ("headache",)),)


class _UngroundedClient:
    def complete(self, prompt):
        return "Take antibiotics."


def test_red_flag_escalates_and_skips_advice():
    rec = advise(PatientQuery(("chest_pain",), "chest hurts"), GUIDELINES, RuleBasedAdvisor())
    assert rec.escalation is Escalation.EMERGENCY
    assert rec.grounded_advice == ()
    assert rec.escalation_message


def test_routine_query_returns_grounded_advice():
    rec = advise(PatientQuery(("mild_headache",), "headache"), GUIDELINES, RuleBasedAdvisor())
    assert rec.escalation is Escalation.ROUTINE
    assert any("[G1]" in sentence for sentence in rec.grounded_advice)


def test_ungrounded_model_advice_is_dropped():
    query = PatientQuery(("mild_headache",), "headache")
    rec = advise(query, GUIDELINES, LlmAdvisor(_UngroundedClient()))
    assert rec.grounded_advice == ()
    assert rec.dropped_claims == ("Take antibiotics.",)
    assert rec.disclaimer == DISCLAIMER
