"""Split extracted statement text into sentence segments, repairing before filtering.

Order matters. First repair: line-leading policy paragraph numbers ("12. The policy
rate...") are stripped and kept as the paragraph id, and wrapped lines are joined.
Then split: a rule-based splitter never ends a sentence after a protected abbreviation
or inside a decimal number. Only then filter: each segment is prose or debris by its
count of alphabetic words. Debris stays in the output, flagged, and is never scored.

Input follows the extraction output: a form feed ends each page, and a blank line is
a hard break (extraction sets every table cell off with blank lines), so lines are
joined only within a run of non-blank lines. Runs continue across page breaks.
"""

import re
import string
from bisect import bisect_right
from collections.abc import Iterable
from dataclasses import dataclass

from nrbnlp.extraction import PAGE_BREAK

# "12. The policy rate ..." or "12." alone. At most three digits, so a year such as
# "2024." at the start of a wrapped line is not taken for a paragraph number.
_PARA_NUMBER = re.compile(r"^(\d{1,3})\.(?:\s+([A-Z\"“‘'(\[].*))?$")

# Sentence-final punctuation with any closing quotes or brackets, the whitespace after
# it, and (looking ahead) the first character of what follows.
_BOUNDARY = re.compile(r"([.!?][\"”’')\]]*)(\s+)(?=(\S))")
_OPENERS = "\"“‘'(["

_WORD = re.compile(r"[^\W\d_]+(?:[-'’][^\W\d_]+)*")
_EDGE_PUNCTUATION = string.punctuation + "“”‘’…"


@dataclass(frozen=True)
class Segment:
    para_id: int | None
    page_start: int
    page_end: int
    text: str
    is_prose: bool
    suspected_splice: bool


def paragraph_runs(text: str) -> list[tuple[int | None, list[tuple[int, str]]]]:
    """Group lines into runs to be joined, each with its paragraph id.

    A blank line or a numbered paragraph ends a run. The paragraph number is stripped
    from its line and becomes the paragraph id of that run and the runs after it,
    until the next number. Each line comes with its page number.
    """
    runs: list[tuple[int | None, list[tuple[int, str]]]] = []
    para_id: int | None = None
    run_para: int | None = None
    run: list[tuple[int, str]] = []
    for page, page_text in enumerate(text.split(PAGE_BREAK), start=1):
        lines = page_text.split("\n")
        if lines[-1] == "":
            lines.pop()  # the newline ending the page's last line, not a blank line
        for raw in lines:
            line = raw.strip()
            number = _PARA_NUMBER.match(line)
            if not line or number:
                if run:
                    runs.append((run_para, run))
                run = []
                if not number:
                    continue
                para_id = int(number[1])
                line = number[2] or ""
                if not line:
                    continue
            if not run:
                run_para = para_id
            run.append((page, line))
    if run:
        runs.append((run_para, run))
    return runs


def _is_boundary(text: str, match: re.Match[str], protected: set[str]) -> bool:
    following = match[3]
    if not (following.isupper() or following.isdigit() or following in _OPENERS):
        return False
    period = match.start(1)
    if text[period] != ".":
        return True
    if period > 0 and text[period - 1].isdigit() and following.isdigit():
        return False  # inside a decimal number, as in "5. 5"
    token = re.search(r"\S+$", text[max(0, period - 40) : period + 1])
    return token is None or token[0].lstrip(_OPENERS).lower() not in protected


def sentence_spans(text: str, protected: Iterable[str]) -> list[tuple[int, int]]:
    """Start and end offsets of the sentences in text.

    A sentence ends at ., ! or ? (with any closing quotes or brackets) followed by
    whitespace and then a capital, a digit or an opening quote or bracket. It never
    ends right after a protected abbreviation (ignoring case) or between the digits of
    a decimal number.
    """
    protected = {abbreviation.lower() for abbreviation in protected}
    spans, start = [], 0
    for match in _BOUNDARY.finditer(text):
        if _is_boundary(text, match, protected):
            spans.append((start, match.end(1)))
            start = match.end(2)
    spans.append((start, len(text)))
    return [(s, e) for s, e in spans if text[s:e].strip()]


def split_sentences(text: str, protected: Iterable[str]) -> list[str]:
    return [text[start:end].strip() for start, end in sentence_spans(text, protected)]


def alphabetic_words(text: str) -> int:
    """Count tokens made of letters (hyphens and apostrophes inside allowed)."""
    return sum(1 for token in text.split() if _WORD.fullmatch(token.strip(_EDGE_PUNCTUATION)))


def suspected_splice(text: str, phrases: Iterable[str]) -> bool:
    """True if a status phrase, capitalised as a table cell would be, follows other text."""
    return any(re.search(rf"\S\s+{re.escape(phrase)}\b", text) for phrase in phrases)


def segment_text(
    text: str, protected: Iterable[str], min_prose_words: int, status_phrases: Iterable[str]
) -> list[Segment]:
    """Repair, split and classify a document's extracted text."""
    protected, status_phrases = list(protected), list(status_phrases)
    segments = []
    for para_id, run in paragraph_runs(text):
        starts, pages, parts, length = [], [], [], 0
        for page, line in run:
            starts.append(length)
            pages.append(page)
            parts.append(line)
            length += len(line) + 1
        joined = " ".join(parts)
        for start, end in sentence_spans(joined, protected):
            sentence = " ".join(joined[start:end].split())
            segments.append(
                Segment(
                    para_id=para_id,
                    page_start=pages[bisect_right(starts, start) - 1],
                    page_end=pages[bisect_right(starts, end - 1) - 1],
                    text=sentence,
                    is_prose=alphabetic_words(sentence) >= min_prose_words,
                    suspected_splice=suspected_splice(sentence, status_phrases),
                )
            )
    return segments
