"""Answer a patient query from a guideline file and write the result to stdout.

Runs with the offline `RuleBasedAdvisor`, so it works with no API key. Swap in
`LlmAdvisor` with a real client for model-drafted advice.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from healthcare_agent.advisor import RuleBasedAdvisor
from healthcare_agent.models import Guideline, PatientQuery, Recommendation
from healthcare_agent.pipeline import advise


def _guideline(raw: dict[str, Any]) -> Guideline:
    """Build a guideline from one JSON object."""
    return Guideline(
        snippet_id=str(raw["snippet_id"]),
        text=str(raw["text"]),
        keywords=tuple(str(term) for term in raw.get("keywords", ())),
    )


def load_guidelines(path: Path) -> list[Guideline]:
    """Read the guideline snippets from a JSON file."""
    return [_guideline(row) for row in json.loads(path.read_text(encoding="utf-8"))]


def load_query(path: Path) -> PatientQuery:
    """Read the patient's symptoms and question from a JSON file."""
    raw = json.loads(path.read_text(encoding="utf-8"))
    return PatientQuery(
        symptoms=tuple(str(symptom) for symptom in raw.get("symptoms", ())),
        question=str(raw.get("question", "")),
    )


def format_recommendation(recommendation: Recommendation) -> str:
    """Render the recommendation as plain text, with its triage level and advice."""
    lines = [f"Triage: {recommendation.escalation.name}"]
    if recommendation.escalation_message:
        lines.append(f"Action: {recommendation.escalation_message}")
    elif recommendation.grounded_advice:
        lines.append("Advice:")
        lines.extend(f"  - {sentence}" for sentence in recommendation.grounded_advice)
    else:
        lines.append("Advice: none grounded in the supplied guidelines.")
    if recommendation.dropped_claims:
        lines.append(f"Dropped as ungrounded: {len(recommendation.dropped_claims)}")
    lines.append(recommendation.disclaimer)
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    """Answer the query against the guidelines and write the result to stdout."""
    parser = argparse.ArgumentParser(description="Grounded health guidance with triage.")
    parser.add_argument("query", type=Path, help="patient query JSON file")
    parser.add_argument("guidelines", type=Path, help="guideline snippets JSON file")
    args = parser.parse_args(argv)

    recommendation = advise(
        load_query(args.query), load_guidelines(args.guidelines), RuleBasedAdvisor()
    )
    sys.stdout.write(format_recommendation(recommendation))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
