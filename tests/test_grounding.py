import pytest
from cases_loader import as_list, case_ids, load_cases

from healthcare_agent.grounding import is_grounded, split_grounded

CASES = load_cases("grounding")


@pytest.mark.parametrize("row", CASES, ids=case_ids(CASES))
def test_is_grounded_matches_cases(row):
    allowed = set(as_list(row["allowed"]))
    assert is_grounded(row["sentence"], allowed) is (row["expected"] == "grounded"), row["why"]


def test_split_separates_grounded_from_dropped():
    grounded, dropped = split_grounded(["keep this [G1].", "drop this."], {"G1"})
    assert grounded == ["keep this [G1]."]
    assert dropped == ["drop this."]
