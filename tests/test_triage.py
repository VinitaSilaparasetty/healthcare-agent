import pytest
from cases_loader import as_list, case_ids, load_cases
from hypothesis import given
from hypothesis import strategies as st

from healthcare_agent.models import Escalation
from healthcare_agent.triage import RED_FLAGS, triage

CASES = load_cases("triage")


@pytest.mark.parametrize("row", CASES, ids=case_ids(CASES))
def test_triage_matches_cases(row):
    got = triage(as_list(row["symptoms"]))
    assert got is Escalation[row["expected"]], row["why"]


@given(symptoms=st.lists(st.sampled_from(sorted(RED_FLAGS)), min_size=1, max_size=4))
def test_any_red_flag_is_emergency(symptoms):
    assert triage(symptoms) is Escalation.EMERGENCY
