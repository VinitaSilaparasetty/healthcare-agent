"""Answer a patient query from a guideline file and write the result to stdout.

Input is validated before anything runs, so a malformed file is reported
clearly rather than crashing part-way. The default provider is the offline
rule-based advisor, which needs no network and is deterministic; pass
--provider ollama (or set ADVISOR_PROVIDER) for model-drafted advice, which
falls back to the rule-based path when the model is unreachable. Triage runs
first whichever provider is chosen, and every run is written to the SQLite
audit trail.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections.abc import Mapping
from dataclasses import replace
from pathlib import Path

from healthcare_agent.audit import AuditStore
from healthcare_agent.config import load_settings
from healthcare_agent.factory import build_advisor
from healthcare_agent.logging_setup import configure_logging
from healthcare_agent.models import Guideline, PatientQuery, Recommendation
from healthcare_agent.service import advise_and_record
from healthcare_agent.validation import InvalidInputError, validate_guidelines, validate_query

INPUT_ERROR = 2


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


def _resolve_provider(chosen: str | None, env: Mapping[str, str]) -> str:
    """Pick the provider: the flag, else ADVISOR_PROVIDER, else offline rule."""
    if chosen:
        return chosen
    return env.get("ADVISOR_PROVIDER", "rule")


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    """Define and read the command-line arguments."""
    parser = argparse.ArgumentParser(description="Grounded health guidance with triage.")
    parser.add_argument("query", type=Path, help="patient query JSON file")
    parser.add_argument("guidelines", type=Path, help="guideline snippets JSON file")
    parser.add_argument(
        "--provider",
        choices=["rule", "ollama"],
        default=None,
        help="advisor to use; defaults to ADVISOR_PROVIDER or rule",
    )
    parser.add_argument("--audit", type=Path, default=None, help="SQLite audit file to write to")
    parser.add_argument("--log-level", default="WARNING", help="logging level, e.g. INFO")
    return parser.parse_args(argv)


def _load_inputs(args: argparse.Namespace) -> tuple[PatientQuery, list[Guideline]]:
    """Read and validate both input files, raising on anything malformed."""
    query = validate_query(json.loads(args.query.read_text(encoding="utf-8")))
    guidelines = validate_guidelines(json.loads(args.guidelines.read_text(encoding="utf-8")))
    return query, guidelines


def main(argv: list[str] | None = None) -> int:
    """Answer the query against the guidelines and write the result to stdout."""
    args = _parse_args(argv)
    configure_logging(level=args.log_level, stream=sys.stderr)
    try:
        query, guidelines = _load_inputs(args)
    except (InvalidInputError, json.JSONDecodeError) as error:
        sys.stderr.write(f"input error: {error}\n")
        return INPUT_ERROR
    except OSError as error:
        sys.stderr.write(f"cannot read input: {error}\n")
        return INPUT_ERROR

    base = load_settings()
    provider = _resolve_provider(args.provider, os.environ)
    audit_path = str(args.audit) if args.audit else base.audit_path
    settings = replace(base, provider=provider, audit_path=audit_path)

    recommendation = advise_and_record(
        query, guidelines, build_advisor(settings), AuditStore(audit_path)
    )
    sys.stdout.write(format_recommendation(recommendation))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
