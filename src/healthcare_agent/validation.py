"""Turn untrusted query and guideline JSON into typed records, or reject it.

External input is never trusted: the API and the CLI both pass raw parsed JSON
through here first. A malformed or oversized payload raises InvalidInputError
naming the offending field, so the caller can answer with a clear error instead
of crashing part-way through a recommendation.
"""

from __future__ import annotations

from typing import Any

from healthcare_agent.models import Guideline, PatientQuery

MAX_SYMPTOMS = 50
MAX_QUESTION_CHARS = 2_000
MAX_GUIDELINES = 200
MAX_GUIDELINE_CHARS = 5_000
MAX_KEYWORDS = 50


class InvalidInputError(ValueError):
    """Raised when input fails a structural, semantic or size check.

    Args:
        field: The field the failure is about, so a caller can point the user
            at it: "symptoms", "question", "snippet_id", "text", "keywords",
            "root" for the whole payload, or "row" for a non-object list item.
        message: What is wrong with that field.
    """

    def __init__(self, field: str, message: str) -> None:
        """Store the field and build a 'field: message' error string."""
        super().__init__(f"{field}: {message}")
        self.field = field


def _bounded_strings(container: dict[str, Any], key: str, limit: int) -> tuple[str, ...]:
    """Return the string items at `key`, requiring a bounded list of strings."""
    items = container.get(key, [])
    if not isinstance(items, list) or any(not isinstance(item, str) for item in items):
        raise InvalidInputError(key, f"{key} must be a list of strings")
    if len(items) > limit:
        raise InvalidInputError(key, f"more than {limit} {key}")
    return tuple(items)


def validate_query(raw: object) -> PatientQuery:
    """Validate a parsed query payload and return a PatientQuery, or raise.

    Args:
        raw: The object decoded from the query JSON. Symptoms default to empty
            and a missing question becomes the empty string.
    """
    if not isinstance(raw, dict):
        raise InvalidInputError("root", "query must be a JSON object")
    symptoms = _bounded_strings(raw, "symptoms", MAX_SYMPTOMS)
    question = raw.get("question", "")
    if not isinstance(question, str):
        raise InvalidInputError("question", "question must be a string")
    if len(question) > MAX_QUESTION_CHARS:
        raise InvalidInputError("question", f"question is longer than {MAX_QUESTION_CHARS} chars")
    return PatientQuery(symptoms=symptoms, question=question)


def _guideline(raw: object) -> Guideline:
    """Build one Guideline from a raw object, or raise naming the bad field."""
    if not isinstance(raw, dict):
        raise InvalidInputError("row", "each guideline must be an object")
    snippet_id = raw.get("snippet_id")
    if not isinstance(snippet_id, str) or not snippet_id.strip():
        raise InvalidInputError("snippet_id", "snippet_id must be a non-empty string")
    text = raw.get("text")
    if not isinstance(text, str) or not text.strip():
        raise InvalidInputError("text", "text must be a non-empty string")
    if len(text) > MAX_GUIDELINE_CHARS:
        raise InvalidInputError("text", f"text is longer than {MAX_GUIDELINE_CHARS} characters")
    keywords = _bounded_strings(raw, "keywords", MAX_KEYWORDS)
    return Guideline(snippet_id=snippet_id, text=text, keywords=keywords)


def validate_guidelines(raw: object) -> list[Guideline]:
    """Validate a parsed guideline list and return typed guidelines, or raise.

    Args:
        raw: The object decoded from the guidelines JSON. An empty list is
            valid and leaves nothing for advice to cite.
    """
    if not isinstance(raw, list):
        raise InvalidInputError("root", "guidelines must be a JSON list")
    if len(raw) > MAX_GUIDELINES:
        raise InvalidInputError("root", f"more than {MAX_GUIDELINES} guidelines")
    return [_guideline(item) for item in raw]
