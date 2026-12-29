import json

import pytest
from cases_loader import case_ids, load_cases

from healthcare_agent.models import Guideline, PatientQuery
from healthcare_agent.validation import (
    MAX_GUIDELINE_CHARS,
    MAX_GUIDELINES,
    MAX_QUESTION_CHARS,
    MAX_SYMPTOMS,
    InvalidInputError,
    validate_guidelines,
    validate_query,
)

QUERY_CASES = load_cases("validation_query")
GUIDELINE_CASES = load_cases("validation_guidelines")


@pytest.mark.parametrize("row", QUERY_CASES, ids=case_ids(QUERY_CASES))
def test_validate_query_cases(row):
    payload = json.loads(row["raw"])
    if row["expected"] == "ok":
        query = validate_query(payload)
        assert isinstance(query, PatientQuery)
        assert query.symptoms == tuple(payload.get("symptoms", []))
    else:
        with pytest.raises(InvalidInputError) as caught:
            validate_query(payload)
        assert caught.value.field == row["expected"]


@pytest.mark.parametrize("row", GUIDELINE_CASES, ids=case_ids(GUIDELINE_CASES))
def test_validate_guidelines_cases(row):
    payload = json.loads(row["raw"])
    if row["expected"] == "ok":
        guidelines = validate_guidelines(payload)
        assert [g.snippet_id for g in guidelines] == [item["snippet_id"] for item in payload]
        assert all(isinstance(item, Guideline) for item in guidelines)
    else:
        with pytest.raises(InvalidInputError) as caught:
            validate_guidelines(payload)
        assert caught.value.field == row["expected"]


def test_rejects_too_many_symptoms():
    payload = {"symptoms": [f"s{i}" for i in range(MAX_SYMPTOMS + 1)]}
    with pytest.raises(InvalidInputError) as caught:
        validate_query(payload)
    assert caught.value.field == "symptoms"


def test_rejects_oversized_question():
    payload = {"question": "x" * (MAX_QUESTION_CHARS + 1)}
    with pytest.raises(InvalidInputError) as caught:
        validate_query(payload)
    assert caught.value.field == "question"


def test_accepts_question_at_the_limit():
    query = validate_query({"question": "x" * MAX_QUESTION_CHARS})
    assert len(query.question) == MAX_QUESTION_CHARS


def test_rejects_oversized_guideline_text():
    rows = [{"snippet_id": "G1", "text": "x" * (MAX_GUIDELINE_CHARS + 1)}]
    with pytest.raises(InvalidInputError) as caught:
        validate_guidelines(rows)
    assert caught.value.field == "text"


def test_rejects_too_many_guidelines():
    rows = [{"snippet_id": f"G{i}", "text": "t"} for i in range(MAX_GUIDELINES + 1)]
    with pytest.raises(InvalidInputError) as caught:
        validate_guidelines(rows)
    assert caught.value.field == "root"
