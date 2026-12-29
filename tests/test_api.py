import pytest
from fastapi.testclient import TestClient

from healthcare_agent.advisor import RuleBasedAdvisor
from healthcare_agent.api import create_app
from healthcare_agent.audit import AuditStore
from healthcare_agent.config import load_settings

GUIDELINE = {"snippet_id": "G1", "text": "Rest and fluids help", "keywords": ["headache"]}


@pytest.fixture
def client(tmp_path):
    settings = load_settings({"ADVISOR_PROVIDER": "rule"})
    store = AuditStore(str(tmp_path / "trail.db"))
    app = create_app(settings=settings, store=store, advisor=RuleBasedAdvisor())
    return TestClient(app), store


def test_health_reports_the_provider(client):
    test_client, _ = client
    response = test_client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "provider": "rule"}


def test_routine_query_returns_grounded_advice_and_is_recorded(client):
    test_client, store = client
    query = {"symptoms": ["mild_headache"], "question": "headache"}
    response = test_client.post("/advise", json={"query": query, "guidelines": [GUIDELINE]})
    assert response.status_code == 200
    payload = response.json()
    assert payload["escalation"] == "ROUTINE"
    assert any("[G1]" in sentence for sentence in payload["grounded_advice"])
    assert store.recent()[0].escalation == "ROUTINE"


def test_emergency_query_skips_advice(client):
    test_client, _ = client
    query = {"symptoms": ["chest_pain"], "question": "chest hurts"}
    response = test_client.post("/advise", json={"query": query, "guidelines": [GUIDELINE]})
    payload = response.json()
    assert payload["escalation"] == "EMERGENCY"
    assert payload["grounded_advice"] == []
    assert payload["escalation_message"]


def test_blank_guideline_text_is_rejected_with_a_named_field(client):
    test_client, _ = client
    query = {"symptoms": ["cough"]}
    blank = {"snippet_id": "G1", "text": "   "}
    response = test_client.post("/advise", json={"query": query, "guidelines": [blank]})
    assert response.status_code == 422
    assert response.json()["detail"]["field"] == "text"
