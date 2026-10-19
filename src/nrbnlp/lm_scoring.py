"""Loughran-McDonald word-list scores of statement prose.

Decision 8 of notes/experiments/2026-10-18_decisions-before-freeze.md, read from config:

- A word is in a category when its row of the Master Dictionary holds a positive year
  in that category's column (lm.positive_years_only). The columns hold the year a word
  joined the list, and a negative year marks a word LM removed from it. With
  positive_years_only false, any non-zero value counts, as before decision 8.
- "may" is the month, and counts in no category, when it follows one of the
  configured prefixes ("mid-May"), when a number is among the configured number of
  tokens before or after it in the same text ("15 May", "May 2020"), or, when
  capitalised_not_first is set, when it is capitalised and not the text's first word
  ("in May the Bank") (lm.exclude_may_month and lm.may_month). With
  digits_for_lower_case false, the number condition applies to a capitalised "may"
  only, so a lower-case one is the month only after a prefix. It still counts as a
  word.

No stopword is removed: modal verbs such as "may", "could" and "will" are the signal.

Words are runs of letters, upper-cased. An apostrophe inside a word is kept ("NRB's"
is one word) and a hyphen splits ("mid-May" is two), since the dictionary has no
hyphenated entries. Numbers are not words. For the month rule a token is a word or a
run of digits, so "5.5" is two tokens and "15th" is the tokens 15 and th. A proportion
is a category's words over all words, whether or not they are in the dictionary.
"""

import csv
import math
import re
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

CATEGORIES = (
    "Uncertainty",
    "Strong_Modal",
    "Weak_Modal",
    "Negative",
    "Positive",
    "Litigious",
    "Constraining",
)

# The word the month rule applies to, upper-cased as words() returns it, and the key
# under which category_counts counts the "may" words it takes for the month.
MAY = "MAY"
MAY_MONTH = "may_month"

_LETTERS = r"[^\W\d_]+(?:['’][^\W\d_]+)*"
_WORD = re.compile(_LETTERS)
# Words and runs of digits, for the month rule. Its letter matches are exactly _WORD's.
_TOKEN = re.compile(rf"{_LETTERS}|\d+")


@dataclass(frozen=True)
class MayMonth:
    """When "may" is the month.

    After one of preceded_by; with a number within digit_window tokens, when it is
    capitalised or digits_for_lower_case is true; or, when capitalised_not_first is
    true, capitalised and not the first word of its text.
    """

    preceded_by: tuple[str, ...]
    digit_window: int
    digits_for_lower_case: bool
    capitalised_not_first: bool


def may_month_rule(settings: Mapping[str, Any]) -> MayMonth | None:
    """The month rule from config's lm section, or None when exclude_may_month is false."""
    if not settings["exclude_may_month"]:
        return None
    rule = settings["may_month"]
    return MayMonth(
        preceded_by=tuple(rule["preceded_by"]),
        digit_window=int(rule["digit_window"]),
        digits_for_lower_case=bool(rule["digits_for_lower_case"]),
        capitalised_not_first=bool(rule["capitalised_not_first"]),
    )


def load_dictionary(
    path: Path, categories: Sequence[str] = CATEGORIES, *, positive_years_only: bool
) -> dict[str, frozenset[str]]:
    """The upper-case words of each category.

    A word is in a category when its value in that column is a positive year, or with
    positive_years_only false, any non-zero value (a negative year included).
    """
    # The csv module, not pandas, which would read the word NULL as a missing value.
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        missing = [c for c in ("Word", *categories) if c not in (reader.fieldnames or ())]
        if missing:
            raise ValueError(f"{path.name} has no column {', '.join(missing)}")
        members: dict[str, set[str]] = {category: set() for category in categories}
        for row in reader:
            for category in categories:
                year = int(row[category])
                if year > 0 or (year < 0 and not positive_years_only):
                    members[category].add(row["Word"].upper())
    return {category: frozenset(words) for category, words in members.items()}


def words(text: str) -> list[str]:
    """Upper-cased words of text, every one of them: no stopword is removed."""
    return [match[0].upper().replace("’", "'") for match in _WORD.finditer(text)]


def word_spans(text: str) -> list[tuple[int, int]]:
    """Character offsets of the words of text, in the order words() returns them."""
    return [match.span() for match in _WORD.finditer(text)]


def month_reasons(text: str, rule: MayMonth) -> list[str]:
    """For each word of text, in words() order, why it is the month "may", or "".

    The reason names each condition that holds, joined by "; ": the prefix that
    precedes it, a number within the window (for a lower-case "may" only when
    digits_for_lower_case is true), and capitalised after the first word. A prefix
    counts only when no letter comes right before it. Capitalised means an upper-case
    first letter, and the first word is the first of words(text).
    """
    tokens = list(_TOKEN.finditer(text))
    reasons = []
    for i, token in enumerate(tokens):
        if token[0][0].isdigit():
            continue
        found = []
        if token[0].upper() == MAY:
            before = text[: token.start()].lower()
            for prefix in rule.preceded_by:
                start = len(before) - len(prefix)
                if before.endswith(prefix.lower()) and not (start and before[start - 1].isalpha()):
                    found.append(f"after {prefix}")
            window = rule.digit_window
            near = tokens[max(0, i - window) : i] + tokens[i + 1 : i + 1 + window]
            capitalised = token[0][0].isupper()
            if (capitalised or rule.digits_for_lower_case) and any(t[0][0].isdigit() for t in near):
                found.append(f"number within {rule.digit_window} tokens")
            if rule.capitalised_not_first and reasons and capitalised:
                found.append("capitalised, not the first word")
        reasons.append("; ".join(found))
    return reasons


def category_counts(
    text: str, dictionary: Mapping[str, frozenset[str]], may_month: MayMonth | None
) -> tuple[int, Counter[str]]:
    """Words in text and each category's words in it, the month "may" in none.

    The counter also holds MAY_MONTH, the number of "may" words taken for the month.
    """
    found = words(text)
    months = month_reasons(text, may_month) if may_month else [""] * len(found)
    counts = Counter[str]()
    for word, month in zip(found, months, strict=True):
        if month:
            counts[MAY_MONTH] += 1
        else:
            counts.update(category for category, members in dictionary.items() if word in members)
    return len(found), counts


def word_hits(
    texts: Iterable[str], members: frozenset[str], may_month: MayMonth | None
) -> Counter[str]:
    """How often each word of members occurs in texts, the month "may" left out.

    Summed over the words, the counts give the category count that score() reports.
    """
    hits = Counter[str]()
    for text in texts:
        found = words(text)
        months = month_reasons(text, may_month) if may_month else [""] * len(found)
        hits.update(w for w, month in zip(found, months, strict=True) if not month and w in members)
    return hits


def score(
    texts: Iterable[str],
    dictionary: Mapping[str, frozenset[str]],
    *,
    may_month: MayMonth | None,
) -> dict[str, float]:
    """Total words, each category's count and proportion, modal confidence, and months.

    Columns are named after the lower-cased category, as in uncertainty_count and
    uncertainty_prop. Modal confidence is strong / (strong + weak) modal words, a
    descriptive figure (h2.modal_confidence). Both are NaN when undefined: proportions
    without words, modal confidence without modals. may_month_count is the number of
    "may" words taken for the month and counted in no category (0 without the rule).
    """
    total, counts = 0, Counter[str]()
    for text in texts:
        n, found = category_counts(text, dictionary, may_month)
        total += n
        counts += found
    row: dict[str, float] = {"total_words": total}
    for category in dictionary:
        name = category.lower()
        row[f"{name}_count"] = counts[category]
        row[f"{name}_prop"] = counts[category] / total if total else math.nan
    strong, weak = counts["Strong_Modal"], counts["Weak_Modal"]
    row["modal_confidence"] = strong / (strong + weak) if strong + weak else math.nan
    row[f"{MAY_MONTH}_count"] = counts[MAY_MONTH]
    return row
