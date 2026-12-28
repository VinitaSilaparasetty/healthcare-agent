"""Keep only advice that cites a supplied guideline snippet.

A health recommendation that is not traceable to a source is the dangerous kind.
Every advice sentence has to carry a '[snippet_id]' that names a guideline the
caller supplied; anything else is dropped rather than shown.
"""

from __future__ import annotations

import re
from collections.abc import Sequence

_CITATION = re.compile(r"\[([A-Za-z0-9_-]+)\]")


def cited_ids(sentence: str) -> set[str]:
    """The snippet ids a sentence cites, read from its '[id]' markers."""
    return set(_CITATION.findall(sentence))


def is_grounded(sentence: str, allowed_ids: set[str]) -> bool:
    """True when the sentence cites at least one of the allowed snippets."""
    return bool(cited_ids(sentence) & allowed_ids)


def split_grounded(sentences: Sequence[str], allowed_ids: set[str]) -> tuple[list[str], list[str]]:
    """Separate grounded sentences from the ungrounded ones that get dropped."""
    grounded = [sentence for sentence in sentences if is_grounded(sentence, allowed_ids)]
    dropped = [sentence for sentence in sentences if not is_grounded(sentence, allowed_ids)]
    return grounded, dropped
