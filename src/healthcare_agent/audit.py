"""A persisted, queryable audit trail of guidance decisions in SQLite.

Every recommendation writes one row: when it ran, the symptoms and question it
answered, the triage level, the seek-care message if triage stopped there, the
sentences that were kept as grounded and the ones dropped as ungrounded. This
is the grounding and triage guarantee made inspectable, so a reviewer can read
back exactly what each answer rested on and what was withheld.
"""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Callable
from contextlib import closing
from dataclasses import dataclass
from datetime import UTC, datetime

from healthcare_agent.models import PatientQuery, Recommendation

DEFAULT_RECENT_LIMIT = 100

_SCHEMA = """
CREATE TABLE IF NOT EXISTS recommendations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    advised_at TEXT NOT NULL,
    symptoms TEXT NOT NULL,
    question TEXT NOT NULL,
    escalation TEXT NOT NULL,
    escalation_message TEXT NOT NULL,
    grounded_advice TEXT NOT NULL,
    dropped_claims TEXT NOT NULL
)
"""

_INSERT = (
    "INSERT INTO recommendations "
    "(advised_at, symptoms, question, escalation, escalation_message, "
    "grounded_advice, dropped_claims) VALUES (?, ?, ?, ?, ?, ?, ?)"
)
_SELECT = (
    "SELECT advised_at, symptoms, question, escalation, escalation_message, "
    "grounded_advice, dropped_claims FROM recommendations"
)


@dataclass(frozen=True)
class AuditRecord:
    """One guidance decision together with the query it answered."""

    advised_at: str
    symptoms: tuple[str, ...]
    question: str
    escalation: str
    escalation_message: str
    grounded_advice: tuple[str, ...]
    dropped_claims: tuple[str, ...]


def _utc_now() -> str:
    """Current time in UTC as an ISO 8601 string."""
    return datetime.now(tz=UTC).isoformat()


def record_from_recommendation(
    recommendation: Recommendation,
    query: PatientQuery,
    clock: Callable[[], str] = _utc_now,
) -> AuditRecord:
    """Build an audit record from a recommendation and the query it answered.

    The clock is injectable so a test can pin the timestamp.
    """
    return AuditRecord(
        advised_at=clock(),
        symptoms=query.symptoms,
        question=query.question,
        escalation=recommendation.escalation.name,
        escalation_message=recommendation.escalation_message,
        grounded_advice=recommendation.grounded_advice,
        dropped_claims=recommendation.dropped_claims,
    )


class AuditStore:
    """SQLite-backed store for guidance decisions, created on first use."""

    def __init__(self, path: str) -> None:
        """Open (and, if new, create) the audit database at `path`."""
        self._path = path
        with closing(self._connect()) as connection, connection:
            connection.execute(_SCHEMA)

    def _connect(self) -> sqlite3.Connection:
        """Open a connection to the audit database."""
        return sqlite3.connect(self._path)

    def record(self, entry: AuditRecord) -> None:
        """Append one guidance decision to the trail."""
        with closing(self._connect()) as connection, connection:
            connection.execute(
                _INSERT,
                (
                    entry.advised_at,
                    json.dumps(list(entry.symptoms)),
                    entry.question,
                    entry.escalation,
                    entry.escalation_message,
                    json.dumps(list(entry.grounded_advice)),
                    json.dumps(list(entry.dropped_claims)),
                ),
            )

    def recent(self, limit: int = DEFAULT_RECENT_LIMIT) -> list[AuditRecord]:
        """Return the most recent decisions, newest first."""
        with closing(self._connect()) as connection:
            rows = connection.execute(_SELECT + " ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
        return [_row_to_record(row) for row in rows]


def _row_to_record(row: tuple[str, str, str, str, str, str, str]) -> AuditRecord:
    """Rebuild an AuditRecord from one database row."""
    advised_at, symptoms, question, escalation, escalation_message, grounded, dropped = row
    return AuditRecord(
        advised_at=advised_at,
        symptoms=tuple(json.loads(symptoms)),
        question=question,
        escalation=escalation,
        escalation_message=escalation_message,
        grounded_advice=tuple(json.loads(grounded)),
        dropped_claims=tuple(json.loads(dropped)),
    )
