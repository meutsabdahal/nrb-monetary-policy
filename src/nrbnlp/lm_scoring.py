"""Loughran-McDonald word-list scores of statement prose.

A word is in a category when its row of the Master Dictionary has a non-zero value in
that category's column. The columns hold the year a word joined the list; a negative
year marks a word dropped from it, and is non-zero too, so it counts. No stopword is
removed: modal verbs such as "may", "could" and "will" are the signal.

Words are runs of letters, upper-cased. An apostrophe inside a word is kept ("NRB's"
is one word) and a hyphen splits ("mid-May" is two), since the dictionary has no
hyphenated entries. Numbers are not words. A proportion is a category's words over
all words, whether or not they are in the dictionary.
"""

import csv
import math
import re
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path

CATEGORIES = (
    "Uncertainty",
    "Strong_Modal",
    "Weak_Modal",
    "Negative",
    "Positive",
    "Litigious",
    "Constraining",
)

_WORD = re.compile(r"[^\W\d_]+(?:['’][^\W\d_]+)*")


def load_dictionary(
    path: Path, categories: Sequence[str] = CATEGORIES
) -> dict[str, frozenset[str]]:
    """The upper-case words of each category: those with a non-zero value in its column."""
    # The csv module, not pandas, which would read the word NULL as a missing value.
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        missing = [c for c in ("Word", *categories) if c not in (reader.fieldnames or ())]
        if missing:
            raise ValueError(f"{path.name} has no column {', '.join(missing)}")
        members: dict[str, set[str]] = {category: set() for category in categories}
        for row in reader:
            for category in categories:
                if int(row[category]) != 0:
                    members[category].add(row["Word"].upper())
    return {category: frozenset(words) for category, words in members.items()}


def words(text: str) -> list[str]:
    """Upper-cased words of text, every one of them: no stopword is removed."""
    return [match[0].upper().replace("’", "'") for match in _WORD.finditer(text)]


def word_spans(text: str) -> list[tuple[int, int]]:
    """Character offsets of the words of text, in the order words() returns them."""
    return [match.span() for match in _WORD.finditer(text)]


def score(texts: Iterable[str], dictionary: Mapping[str, frozenset[str]]) -> dict[str, float]:
    """Total words, each category's count and proportion, and modal confidence.

    Columns are named after the lower-cased category, as in uncertainty_count and
    uncertainty_prop. Modal confidence is strong / (strong + weak) modal words. Both
    are NaN when undefined: proportions without words, modal confidence without modals.
    """
    total, counts = 0, Counter[str]()
    for text in texts:
        for word in words(text):
            total += 1
            counts.update(category for category, members in dictionary.items() if word in members)
    row: dict[str, float] = {"total_words": total}
    for category in dictionary:
        name = category.lower()
        row[f"{name}_count"] = counts[category]
        row[f"{name}_prop"] = counts[category] / total if total else math.nan
    strong, weak = counts["Strong_Modal"], counts["Weak_Modal"]
    row["modal_confidence"] = strong / (strong + weak) if strong + weak else math.nan
    return row
