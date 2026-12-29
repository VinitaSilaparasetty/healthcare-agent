import pytest
from fakes import AlwaysFailsTransport

from healthcare_agent.advisor import FallbackAdvisor, RuleBasedAdvisor
from healthcare_agent.config import load_settings
from healthcare_agent.factory import build_advisor
from healthcare_agent.models import Guideline, PatientQuery

GUIDELINES = (Guideline("G1", "Rest and fluids help a mild headache", ("headache",)),)


def _settings(provider):
    return load_settings({"ADVISOR_PROVIDER": provider, "ADVISOR_BACKOFF_SECONDS": "0"})


def test_rule_provider_builds_rule_based_advisor():
    advisor = build_advisor(_settings("rule"))
    assert isinstance(advisor, RuleBasedAdvisor)
    query = PatientQuery(symptoms=("mild_headache",), question="headache")
    assert any("[G1]" in sentence for sentence in advisor.advise(query, GUIDELINES))


def test_ollama_provider_builds_fallback_advisor():
    advisor = build_advisor(_settings("ollama"), transport=AlwaysFailsTransport())
    assert isinstance(advisor, FallbackAdvisor)
    query = PatientQuery(symptoms=("mild_headache",), question="headache")
    assert any("[G1]" in sentence for sentence in advisor.advise(query, GUIDELINES))


def test_unknown_provider_is_refused():
    with pytest.raises(ValueError, match="unknown provider"):
        build_advisor(_settings("gpt-cloud"))


def test_ollama_advisor_falls_back_to_rules_when_model_is_down():
    advisor = build_advisor(_settings("ollama"), transport=AlwaysFailsTransport())
    query = PatientQuery(symptoms=("mild_headache",), question="headache")
    drafted = advisor.advise(query, GUIDELINES)
    assert any("[G1]" in sentence for sentence in drafted)
