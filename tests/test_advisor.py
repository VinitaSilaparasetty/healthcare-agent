from fakes import FailingClient, RecordingClient

from healthcare_agent.advisor import FallbackAdvisor, LlmAdvisor, RuleBasedAdvisor
from healthcare_agent.models import Guideline, PatientQuery

GUIDELINES = (
    Guideline("G1", "Rest and drink fluids for a mild headache", ("headache", "rest")),
    Guideline("G2", "Apply a cold compress for a sprain", ("sprain",)),
)


class _FakeClient:
    def __init__(self, reply):
        self._reply = reply

    def complete(self, prompt):
        return self._reply


def test_rule_based_returns_only_matching_guidelines():
    query = PatientQuery(symptoms=("mild_headache",), question="headache advice")
    advice = RuleBasedAdvisor().advise(query, GUIDELINES)
    assert len(advice) == 1
    assert "[G1]" in advice[0]


def test_rule_based_cites_every_sentence():
    query = PatientQuery(symptoms=(), question="headache and sprain")
    advice = RuleBasedAdvisor().advise(query, GUIDELINES)
    assert advice
    assert all("[" in sentence for sentence in advice)


def test_llm_splits_reply_into_sentences():
    advice = LlmAdvisor(_FakeClient("Line one [G1].\nLine two [G2].")).advise(
        PatientQuery((), "q"), GUIDELINES
    )
    assert advice == ["Line one [G1].", "Line two [G2]."]


def test_fallback_uses_primary_when_it_succeeds():
    primary = LlmAdvisor(RecordingClient(reply="Rest [G1]."))
    advisor = FallbackAdvisor(primary, RuleBasedAdvisor())
    advice = advisor.advise(PatientQuery((), "headache"), GUIDELINES)
    assert advice == ["Rest [G1]."]


def test_fallback_switches_to_rules_when_primary_raises():
    advisor = FallbackAdvisor(LlmAdvisor(FailingClient()), RuleBasedAdvisor())
    query = PatientQuery(symptoms=("mild_headache",), question="headache rest")
    advice = advisor.advise(query, GUIDELINES)
    assert any("[G1]" in sentence for sentence in advice)
