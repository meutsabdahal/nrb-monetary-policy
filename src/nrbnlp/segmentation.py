"""Split extracted statement text into sentence segments, repairing before filtering.

Order matters. First repair: running page headers and footers are lifted out of the
text flow, line-leading policy paragraph numbers ("12. The policy rate...") are
stripped and kept as the paragraph id, and wrapped lines are joined. Then split: a
rule-based splitter never ends a sentence after a protected abbreviation or inside a
decimal number, and a list marker such as "b." starts a segment instead of ending one.
Only then filter: a segment is prose when it has enough alphabetic words and is not a
running header or footer or text from a rotated page. Everything else is debris, which
stays in the output, flagged, and is never scored.

Input follows the extraction output: a form feed ends each page, and a blank line is
a hard break (extraction sets every table cell off with blank lines), so lines are
joined only within a run of non-blank lines. Runs continue across page breaks.

Sections, when heading rules are given, come from the statements' own headings: a
short line standing alone right before a numbered paragraph that continues the
paragraph numbering, after any table of contents page. Each segment is labelled with
the last heading before it, up to the end of the page that holds the last numbered
paragraph; front matter before the first heading and back matter after that page
(appendices, statistical tables) have no section. Labels never change a segment's
text, boundaries or prose flag.
"""

import re
import string
from bisect import bisect_right
from collections import Counter
from collections.abc import Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass, field

from nrbnlp.extraction import PAGE_BREAK

# "12. The policy rate ..." or "12." alone. At most three digits, so a year such as
# "2024." at the start of a wrapped line is not taken for a paragraph number.
_PARA_NUMBER = re.compile(r"^(\d{1,3})\.(?:\s+([A-Z\"“‘'(\[].*))?$")

# Sentence-final punctuation with any closing quotes or brackets, the whitespace after
# it, and (looking ahead) the first character of what follows.
_BOUNDARY = re.compile(r"([.!?][\"”’')\]]*)(\s+)(?=(\S))")
_OPENERS = "\"“‘'(["

# Item markers of lettered or roman-numbered lists: "a.", "b.", "ii.", "iv.".
_LIST_MARKER = re.compile(r"[a-z]\.|[ivx]{2,4}\.")

_WORD = re.compile(r"[^\W\d_]+(?:[-'’][^\W\d_]+)*")
_EDGE_PUNCTUATION = string.punctuation + "“”‘’…"

# The table of contents heading line, and its dot leaders and page numbers.
_CONTENTS = re.compile(r"(?:table of )?contents", re.I)
_LEADER = re.compile(r"(?:\.\s?){3,}|…+")
_PAGE_NUMBER = re.compile(r"\s+\d+(?:-\d+)?$")
_CLOSERS = "\"”’')]"
# A heading line ending in one of these goes on to the next line.
_SMALL_WORDS = frozenset(
    "a an and as at by for from in into of on or the to with".split()
)  # fmt: skip


@dataclass(frozen=True)
class Segment:
    para_id: int | None
    page_start: int
    page_end: int
    text: str
    is_prose: bool
    suspected_splice: bool
    header_footer: bool = False
    rotated: bool = False
    section_id: int | None = None
    section: str | None = None


@dataclass(frozen=True)
class HeadingRules:
    """Fixed parameters of heading detection, from config."""

    max_words: int
    max_lines: int
    max_paragraph_gap: int


@dataclass(frozen=True)
class Heading:
    section_id: int
    text: str
    page: int
    paragraph: int  # the number of the paragraph the heading stands before
    in_contents: bool | None  # None when the document has no table of contents
    positions: tuple[tuple[int, int], ...]  # (page, line index) of each of its lines


@dataclass(frozen=True)
class Outline:
    headings: tuple[Heading, ...]
    body_end_page: int | None  # the page holding the last numbered paragraph, if any


@dataclass
class _Run:
    para_id: int | None
    lines: list[tuple[int, str]] = field(default_factory=list)
    # (section_id, heading) in force at each line, or None before the first heading.
    sections: list[tuple[int, str] | None] = field(default_factory=list)
    header_footer: bool = False
    # Running headers and footers lifted out of this run, each with the index of the
    # line it came before.
    lifted: list[tuple[int, "_Run"]] = field(default_factory=list)


def _page_lines(text: str) -> list[list[str]]:
    pages = []
    for page_text in text.split(PAGE_BREAK):
        lines = page_text.split("\n")
        if lines[-1] == "":
            lines.pop()  # the newline ending the page's last line, not a blank line
        pages.append([line.strip() for line in lines])
    return pages


def _normalize(line: str) -> str:
    return " ".join(re.sub(r"\d+", "#", line).split())


def _edge_indices(lines: Sequence[str], depth: int) -> set[int]:
    """Indices of a page's first and last depth non-blank lines."""
    if depth <= 0:
        return set()
    filled = [i for i, line in enumerate(lines) if line]
    return set(filled[:depth] + filled[-depth:])


def running_lines(pages: Sequence[Sequence[str]], depth: int, min_pages: int) -> set[str]:
    """Running headers and footers of a document, with digits replaced by "#".

    A line counts when it is among the first or last depth non-blank lines of at least
    min_pages pages. Ignoring digits lets "9 Nepal Rastra Bank" and "10 Nepal Rastra
    Bank" count as the same header. Paragraph numbers ("12." alone at the top of a
    page) never count: they are repaired into paragraph ids instead.
    """
    counts: Counter[str] = Counter()
    for lines in pages:
        counts.update(
            {
                _normalize(lines[i])
                for i in _edge_indices(lines, depth)
                if not _PARA_NUMBER.match(lines[i])
            }
        )
    return {form for form, count in counts.items() if count >= max(min_pages, 1)}


def _key(text: str) -> str:
    return " ".join(text.lower().split())


def _contents_entries(lines: Iterable[str]) -> set[str]:
    """Entries of a table of contents page, ignoring case, without leaders or numbers."""
    entries, pending = set(), ""
    for line in lines:
        line = _PAGE_NUMBER.sub("", _LEADER.sub(" ", line)).strip(" .…")
        if not line or line.lower() == "page number":
            continue
        line = f"{pending} {line}".strip()
        if line.split()[-1].lower() in _SMALL_WORDS:
            pending = line
            continue
        pending = ""
        entries.add(_key(line))
    return entries


def _heading_like(line: str, max_words: int) -> bool:
    """A short line that starts with a capital and does not end a sentence or clause."""
    text = line.rstrip(",").strip()
    return (
        0 < len(text.split()) <= max_words
        and text[0].isupper()
        and re.search(r"[^\W\d_]{2}", text) is not None
        and ":" not in text
        and _LEADER.search(text) is None
        and text.rstrip(_CLOSERS)[-1:] not in (".", ";", "!", "?")
    )


def outline(
    text: str, rules: HeadingRules, header_footer_lines: int = 0, min_running_pages: int = 1
) -> Outline:
    """The document's section headings, in order, and where its body ends.

    A heading is up to rules.max_lines heading-like lines (rules.max_words words or
    fewer, starting with a capital, without a colon or dot leaders, not ending in . ;
    ! or ?) standing right before a numbered paragraph. That paragraph must continue
    the numbering, at most rules.max_paragraph_gap past the last accepted number, so a
    number that only looks like one (a wrapped "COVID-" leaving "19." at a line start)
    or a table restarting at "1." is never taken for the next paragraph. Running
    headers and footers and blank lines are skipped, and so is everything up to the end
    of the table of contents page. Consecutive heading lines are one heading when
    together they are a contents entry, or when the first ends in a small word ("of").
    The body ends with the page that holds the last paragraph accepted this way.
    """
    pages = _page_lines(text)
    running = running_lines(pages, header_footer_lines, min_running_pages)
    body = []
    for page, lines in enumerate(pages, start=1):
        edges = _edge_indices(lines, header_footer_lines)
        for index, line in enumerate(lines):
            if line and not (
                index in edges and not _PARA_NUMBER.match(line) and _normalize(line) in running
            ):
                body.append((page, index, line))
    entries = None
    at = next((i for i, (_, _, line) in enumerate(body) if _CONTENTS.fullmatch(line)), None)
    if at is not None:
        contents_page = body[at][0]
        entries = _contents_entries(
            line for page, _, line in body[at + 1 :] if page == contents_page
        )
        body = [item for item in body if item[0] > contents_page]

    headings: list[Heading] = []
    pending: list[tuple[int, int, str]] = []
    last, end_page = 0, None
    for page, index, line in body:
        number = _PARA_NUMBER.match(line)
        if number and last < int(number[1]) <= last + rules.max_paragraph_gap:
            groups: list[list[tuple[int, int, str]]] = []
            for item in pending[-rules.max_lines :]:
                if groups:
                    previous = " ".join(part for _, _, part in groups[-1])
                    joined = _key(f"{previous} {item[2]}")
                    if (entries and joined in entries) or previous.split()[
                        -1
                    ].lower() in _SMALL_WORDS:
                        groups[-1].append(item)
                        continue
                groups.append([item])
            for group in groups:
                heading = " ".join(part for _, _, part in group)
                headings.append(
                    Heading(
                        section_id=len(headings) + 1,
                        text=heading,
                        page=group[0][0],
                        paragraph=int(number[1]),
                        in_contents=None if entries is None else _key(heading) in entries,
                        positions=tuple((p, i) for p, i, _ in group),
                    )
                )
            last, end_page, pending = int(number[1]), page, []
        elif not number and _heading_like(line, rules.max_words):
            pending.append((page, index, line.rstrip(",").strip()))
        else:
            pending = []
    return Outline(tuple(headings), end_page)


def _paragraph_runs(
    text: str,
    depth: int,
    min_pages: int,
    starts: Mapping[tuple[int, int], tuple[int, str]] | None = None,
    body_end_page: int | None = None,
) -> list[_Run]:
    """Group lines into runs to be joined, each with its paragraph id.

    A blank line or a numbered paragraph ends a run. The paragraph number is stripped
    from its line and becomes the paragraph id of that run and the runs after it,
    until the next number. A running header or footer becomes a run of its own,
    recorded inside the run it interrupted, which carries on across it. starts maps
    the (page, line index) of each heading's first line to its section, which is in
    force from that line on, up to body_end_page.
    """
    pages = _page_lines(text)
    running = running_lines(pages, depth, min_pages)
    starts = starts or {}
    section: tuple[int, str] | None = None
    runs: list[_Run] = []
    para_id: int | None = None
    run: _Run | None = None

    def close() -> None:
        nonlocal run
        if run is not None:
            runs.append(run)
        run = None

    for page, lines in enumerate(pages, start=1):
        edges = _edge_indices(lines, depth)
        for index, line in enumerate(lines):
            section = starts.get((page, index), section)
            if body_end_page is not None and page > body_end_page:
                section = None
            number = _PARA_NUMBER.match(line)
            if index in edges and not number and _normalize(line) in running:
                header = _Run(para_id, [(page, line)], [section], header_footer=True)
                if run is None:
                    runs.append(header)
                else:
                    run.lifted.append((len(run.lines), header))
                continue
            if not line or number:
                close()
                if not number:
                    continue
                para_id = int(number[1])
                line = number[2] or ""
                if not line:
                    continue
            if run is None:
                run = _Run(para_id)
            run.lines.append((page, line))
            run.sections.append(section)
    close()
    return runs


def _split_at(text: str, match: re.Match[str], protected: set[str]) -> tuple[int, int] | None:
    """Where the sentence before a candidate boundary ends and the next one starts."""
    following = match[3]
    if not (following.isupper() or following.isdigit() or following in _OPENERS):
        return None
    period = match.start(1)
    if text[period] != ".":
        return match.end(1), match.end(2)
    if period > 0 and text[period - 1].isdigit() and following.isdigit():
        return None  # inside a decimal number, as in "5. 5"
    token = re.search(r"\S+$", text[max(0, period - 40) : period + 1])
    word = token[0].lstrip(_OPENERS) if token else ""
    if word.lower() in protected:
        return None
    if _LIST_MARKER.fullmatch(word):
        marker = period + 1 - len(word)
        return marker, marker  # the marker opens the next item
    return match.end(1), match.end(2)


def _trim(text: str, start: int, end: int) -> tuple[int, int]:
    while start < end and text[start].isspace():
        start += 1
    while end > start and text[end - 1].isspace():
        end -= 1
    return start, end


def sentence_spans(text: str, protected: Iterable[str]) -> list[tuple[int, int]]:
    """Start and end offsets of the sentences in text.

    A sentence ends at ., ! or ? (with any closing quotes or brackets) followed by
    whitespace and then a capital, a digit or an opening quote or bracket. It never
    ends right after a protected abbreviation (ignoring case) or between the digits of
    a decimal number. A list marker such as "b." starts the next sentence.
    """
    protected = {abbreviation.lower() for abbreviation in protected}
    spans, start = [], 0
    for match in _BOUNDARY.finditer(text):
        split = _split_at(text, match, protected)
        if split is not None:
            spans.append(_trim(text, start, split[0]))
            start = split[1]
    spans.append(_trim(text, start, len(text)))
    return [(s, e) for s, e in spans if s < e]


def split_sentences(text: str, protected: Iterable[str]) -> list[str]:
    return [text[start:end] for start, end in sentence_spans(text, protected)]


def alphabetic_words(text: str) -> int:
    """Count tokens made of letters (hyphens and apostrophes inside allowed)."""
    return sum(1 for token in text.split() if _WORD.fullmatch(token.strip(_EDGE_PUNCTUATION)))


def suspected_splice(text: str, phrases: Iterable[str]) -> bool:
    """True if a status phrase, capitalised as a table cell would be, follows other text."""
    return any(re.search(rf"\S\s+{re.escape(phrase)}\b", text) for phrase in phrases)


def _run_segments(
    run: _Run,
    protected: list[str],
    min_prose_words: int,
    status_phrases: list[str],
    rotated_pages: set[int],
) -> list[Segment]:
    """Segments of one run, with lifted headers and footers placed in reading order.

    A lifted line goes right after the sentence it interrupted, or between sentences
    when it fell between them.
    """
    starts, pages, length = [], [], 0
    for page, line in run.lines:
        starts.append(length)
        pages.append(page)
        length += len(line) + 1
    joined = " ".join(line for _, line in run.lines)
    lifted = sorted(
        ((starts[index] if index < len(starts) else len(joined)), order, header)
        for order, (index, header) in enumerate(run.lifted)
    )
    segments: list[Segment] = []

    def emit_lifted(before: int) -> None:
        while lifted and lifted[0][0] <= before:
            header = lifted.pop(0)[2]
            segments.extend(
                _run_segments(header, protected, min_prose_words, status_phrases, rotated_pages)
            )

    for start, end in sentence_spans(joined, protected):
        emit_lifted(start)
        sentence = " ".join(joined[start:end].split())
        first_line = bisect_right(starts, start) - 1
        first = pages[first_line]
        last = pages[bisect_right(starts, end - 1) - 1]
        section = run.sections[first_line]
        rotated = any(page in rotated_pages for page in range(first, last + 1))
        segments.append(
            Segment(
                para_id=run.para_id,
                page_start=first,
                page_end=last,
                text=sentence,
                is_prose=not run.header_footer
                and not rotated
                and alphabetic_words(sentence) >= min_prose_words,
                suspected_splice=suspected_splice(sentence, status_phrases),
                header_footer=run.header_footer,
                rotated=rotated,
                section_id=section[0] if section else None,
                section=section[1] if section else None,
            )
        )
    emit_lifted(len(joined))
    return segments


def segment_text(
    text: str,
    protected: Iterable[str],
    min_prose_words: int,
    status_phrases: Iterable[str],
    *,
    rotated_pages: Collection[int] = (),
    header_footer_lines: int = 0,
    min_running_pages: int = 1,
    sections: Outline | None = None,
) -> list[Segment]:
    """Repair, split and classify a document's extracted text.

    Segments touching any of rotated_pages are debris. Running headers and footers are
    looked for among the first and last header_footer_lines non-blank lines of each
    page (none when 0) and must recur on min_running_pages pages. With sections, the
    outline of this text, each segment is labelled with its section; without, none is.
    """
    protected, status_phrases = list(protected), list(status_phrases)
    starts, end = {}, None
    if sections is not None:
        starts = {h.positions[0]: (h.section_id, h.text) for h in sections.headings}
        end = sections.body_end_page
    segments = []
    for run in _paragraph_runs(text, header_footer_lines, min_running_pages, starts, end):
        segments += _run_segments(
            run, protected, min_prose_words, status_phrases, set(rotated_pages)
        )
    return segments
