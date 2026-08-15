#!/usr/bin/env python
"""Stage 04b: stance-lexicon register audit (MT-English vs NRB-English).

WHY THIS EXISTS
The 2026-08-15 gate run found the stance index scoring MT-English far more
dovish than NRB-English in 7 of 7 documents. A term-level breakdown showed the
dovish sides agree (199 vs 205 pooled hits) and the entire gap is a HAWKISH
deficit (13 vs 55), concentrated in three terms that IndicTrans2 simply words
differently ("mandatory cash" for "cash reserve ratio", "inflation" for
"inflationary"). That is an instrument-calibration problem: the v0 lexicon was
written in NRB's English register and does not see the MT register.

This script produces the EVIDENCE needed to fix that properly. For every
lexicon term it reports where the term fires on each side and, using the
Stage 05 sentence alignment, shows what the other rendering wrote in the
counterpart sentence.

WHAT IT DOES NOT DO
It proposes nothing and edits nothing. Candidate wordings are observed corpus
frequencies, not recommendations. Per CLAUDE.md the lexicon is a sourced
artefact: every add or remove must be validated against NRB's own glossary and
Apel and Blix Grimaldi (2012) and logged with a rationale. This script exists
so that validation has data in front of it, not to shortcut it.

Inputs : data/processed/<doc_id>.finbert.json  (prose segments, Stage 04)
         data/processed/aligned_pairs.json     (pair indices, Stage 05)
Outputs: reports/stance_lexicon_evidence.md
         reports/stance_lexicon_counts.csv
         reports/stance_lexicon_occurrences.csv   every firing sentence
"""

import json
import re
from collections import Counter

import pandas as pd

from nrbnlp.config import load_config
from nrbnlp.registry import load_registry
from nrbnlp.stance_index import _count_term, load_stance_lexicon, load_stance_rules

# Minimum |MT - human| hit gap before a term gets a full evidence section.
GAP_THRESHOLD = 3
# Paired examples shown per term.
MAX_EXAMPLES = 5
# Candidate wordings listed per term.
MAX_CANDIDATES = 12

# Function words carry no register information, so they are excluded from the
# candidate lists. Deliberately small and explicit rather than an NLTK download.
_STOP = {
    "the", "a", "an", "and", "or", "but", "if", "of", "to", "in", "on", "at",
    "for", "with", "by", "from", "as", "is", "are", "was", "were", "be", "been",
    "being", "has", "have", "had", "will", "would", "shall", "should", "may",
    "might", "can", "could", "must", "this", "that", "these", "those", "it",
    "its", "which", "who", "whom", "whose", "there", "their", "them", "they",
    "he", "she", "his", "her", "we", "our", "us", "you", "your", "i", "not",
    "no", "also", "such", "than", "then", "so", "up", "out", "into", "over",
    "under", "about", "per", "cent", "percent", "year", "years", "fiscal",
    "month", "months", "bank", "banks", "nepal", "rastra", "rs", "billion",
    "million", "crore", "crores", "total", "review", "period", "during", "same",
}


def _tokens(text):
    return re.findall(r"[a-z]+", text.lower())


def _term_sentences(sentences, term, rules):
    """Indices of sentences where the term fires, using the SAME matcher and the
    SAME disambiguation rules as stance_index, so audit counts cannot drift
    from the measured index."""
    return [i for i, s in enumerate(sentences) if _count_term(term, s.lower(), rules) > 0]


def _ngrams(toks, n):
    return [" ".join(toks[i:i + n]) for i in range(len(toks) - n + 1)]


def _content_ngrams(text, own_toks):
    """Unigrams to trigrams worth proposing: content words, not already in the
    term's own sentence. Multi-word forms matter because the register variants
    are phrases ("mandatory cash ratio"), not single words."""
    toks = _tokens(text)
    out = []
    for n in (1, 2, 3):
        for g in _ngrams(toks, n):
            parts = g.split()
            if all(p in _STOP or len(p) <= 3 for p in parts):
                continue
            if n == 1 and (parts[0] in own_toks or len(parts[0]) <= 3):
                continue
            out.append(g)
    return out


def _candidate_wordings(examples, background):
    """Rank candidate wordings by KEYNESS, not raw frequency.

    Raw counts surface whatever is common in central-bank prose. Keyness scores
    an n-gram by how much more often it appears in this term's counterpart
    sentences than in counterpart sentences generally, which is what lifts
    "mandatory cash ratio" above "financial institutions".
    """
    local = Counter()
    for own, other in examples:
        for g in set(_content_ngrams(other, set(_tokens(own)))):
            local[g] += 1
    n_local = max(len(examples), 1)
    n_bg = max(sum(background.values()), 1)

    scored = []
    for g, c in local.items():
        if c < 2 and len(g.split()) == 1:
            continue  # a single word seen once is noise
        p_local = c / n_local
        p_bg = (background.get(g, 0) + 0.5) / n_bg
        scored.append((g, c, p_local / p_bg))
    scored.sort(key=lambda x: -x[2])
    return [(g, c) for g, c, _ in scored[:MAX_CANDIDATES]]


def main():
    cfg = load_config()
    reg = load_registry(cfg)
    processed = cfg.path("processed")
    reports = cfg.path("reports")
    reports.mkdir(parents=True, exist_ok=True)

    stance_path = str(cfg.path("stance_lexicon"))
    hawkish, dovish = load_stance_lexicon(stance_path)
    rules = load_stance_rules(stance_path)
    terms = [(t, "hawkish") for t in hawkish] + [(t, "dovish") for t in dovish]

    pairs_all = json.loads((processed / "aligned_pairs.json").read_text(encoding="utf-8"))

    # per-term accumulators
    hits = {t: {"mt": 0, "human": 0} for t, _ in terms}
    per_doc_rows = []
    occurrence_rows = []
    # examples[term]["human"] = list of (human_sentence, aligned_mt_sentence)
    examples = {t: {"mt": [], "human": []} for t, _ in terms}

    for doc_id in reg["doc_id"]:
        fb_path = processed / f"{doc_id}.finbert.json"
        if not fb_path.exists():
            continue
        fb = json.loads(fb_path.read_text(encoding="utf-8"))
        mt_sents = [s["sentence"] for s in fb["mt"]]
        hu_sents = [s["sentence"] for s in fb["human"]]

        block = pairs_all.get(doc_id, {})
        # alignment maps, both directions, only if Stage 05 stored indices
        mt2hu, hu2mt = {}, {}
        for p in block.get("pairs", []):
            if "mt_idx" in p and "human_idx" in p:
                mt2hu[p["mt_idx"]] = p["human_idx"]
                hu2mt[p["human_idx"]] = p["mt_idx"]

        for term, side in terms:
            mt_idx = _term_sentences(mt_sents, term, rules)
            hu_idx = _term_sentences(hu_sents, term, rules)
            hits[term]["mt"] += len(mt_idx)
            hits[term]["human"] += len(hu_idx)
            per_doc_rows.append({
                "doc_id": doc_id, "term": term, "side": side,
                "mt_sentences": len(mt_idx), "human_sentences": len(hu_idx),
            })
            # Every firing sentence, so a reader can judge whether the term is
            # firing in a MONETARY sense. Several v0 terms are polysemous
            # ("contain the spread of COVID19" is not a tightening signal), and
            # that can only be settled by reading the occurrences.
            for i in hu_idx:
                occurrence_rows.append({
                    "term": term, "side": side, "rendering": "human",
                    "doc_id": doc_id, "sentence": hu_sents[i],
                })
            for i in mt_idx:
                occurrence_rows.append({
                    "term": term, "side": side, "rendering": "mt",
                    "doc_id": doc_id, "sentence": mt_sents[i],
                })
            # NRB uses the term: what did MT write in the counterpart?
            for i in hu_idx:
                j = hu2mt.get(i)
                if j is not None:
                    examples[term]["human"].append((hu_sents[i], mt_sents[j]))
            # MT uses the term: what did NRB write?
            for i in mt_idx:
                j = mt2hu.get(i)
                if j is not None:
                    examples[term]["mt"].append((mt_sents[i], hu_sents[j]))

    pd.DataFrame(per_doc_rows).to_csv(reports / "stance_lexicon_counts.csv", index=False)
    pd.DataFrame(occurrence_rows).to_csv(
        reports / "stance_lexicon_occurrences.csv", index=False)

    has_indices = any(
        "mt_idx" in p for b in pairs_all.values() for p in b.get("pairs", [])
    )

    # ---- markdown report --------------------------------------------------
    L = []
    L.append("# Stance lexicon register audit: MT-English vs NRB-English\n")
    L.append("Generated by `scripts/04b_audit_stance_lexicon.py`. Counts are ")
    L.append("SENTENCES in which a term fires, pooled over all documents, on the ")
    L.append("prose-filtered text Stage 04 measures.\n\n")
    L.append("**This report proposes nothing.** Candidate wordings are observed ")
    L.append("corpus frequencies. Validate every change against NRB's glossary and ")
    L.append("Apel and Blix Grimaldi (2012), and log each add or remove with a ")
    L.append("rationale (CLAUDE.md).\n\n")
    L.append("Two distinct issues are visible in the examples below and they need ")
    L.append("separating. **Register coverage:** a concept is present on both sides ")
    L.append("but worded differently, so the term misses it. **Polysemy:** a term ")
    L.append("fires in a non-monetary sense and should not have counted at all. ")
    L.append("Only reading the occurrences settles which applies, so every firing ")
    L.append("sentence is dumped to `stance_lexicon_occurrences.csv`.\n\n")
    if not has_indices:
        L.append("> **Paired evidence unavailable.** `aligned_pairs.json` has no ")
        L.append("`mt_idx`/`human_idx`. Re-run Stage 05, then re-run this audit.\n\n")

    tot_h_mt = sum(hits[t]["mt"] for t, s in terms if s == "hawkish")
    tot_h_hu = sum(hits[t]["human"] for t, s in terms if s == "hawkish")
    tot_d_mt = sum(hits[t]["mt"] for t, s in terms if s == "dovish")
    tot_d_hu = sum(hits[t]["human"] for t, s in terms if s == "dovish")
    L.append("## Totals (sentences firing)\n\n")
    L.append("| side | MT | NRB-English | diff |\n|---|---|---|---|\n")
    L.append(f"| hawkish | {tot_h_mt} | {tot_h_hu} | {tot_h_mt - tot_h_hu:+d} |\n")
    L.append(f"| dovish | {tot_d_mt} | {tot_d_hu} | {tot_d_mt - tot_d_hu:+d} |\n\n")

    L.append("## All terms\n\n")
    L.append("| term | side | MT | NRB | diff |\n|---|---|---|---|---|\n")
    for term, side in sorted(terms, key=lambda x: hits[x[0]]["mt"] - hits[x[0]]["human"]):
        m, h = hits[term]["mt"], hits[term]["human"]
        flag = " **" if abs(m - h) >= GAP_THRESHOLD else ""
        L.append(f"| {term}{flag} | {side} | {m} | {h} | {m - h:+d} |\n")
    L.append(f"\nTerms marked `**` differ by at least {GAP_THRESHOLD} sentences ")
    L.append("and have an evidence section below.\n\n")

    dead = [t for t, _ in terms if hits[t]["mt"] == 0 and hits[t]["human"] == 0]
    if dead:
        L.append("## Terms that never fire on either side\n\n")
        L.append("Present in v0 but absent from this corpus. Candidates for removal, ")
        L.append("or evidence the seed list was drawn from a different register.\n\n")
        L.append(", ".join(f"`{t}`" for t in dead) + "\n\n")

    # Background n-gram distribution over ALL counterpart sentences, so keyness
    # is measured against ordinary central-bank prose rather than nothing.
    background = Counter()
    for t, _ in terms:
        for key in ("mt", "human"):
            for _own, other in examples[t][key]:
                for g in set(_content_ngrams(other, set())):
                    background[g] += 1

    L.append("## Evidence by term\n\n")
    gap_terms = [
        (t, s) for t, s in terms
        if abs(hits[t]["mt"] - hits[t]["human"]) >= GAP_THRESHOLD
    ]
    gap_terms.sort(key=lambda x: -abs(hits[x[0]]["mt"] - hits[x[0]]["human"]))

    for term, side in gap_terms:
        m, h = hits[term]["mt"], hits[term]["human"]
        L.append(f"### `{term}` ({side}): MT {m}, NRB {h} ({m - h:+d})\n\n")
        # the deficit side is the informative one
        key = "human" if h > m else "mt"
        other_name = "MT" if key == "human" else "NRB-English"
        own_name = "NRB-English" if key == "human" else "MT"
        ex = examples[term][key]
        if not ex:
            L.append("No aligned counterpart sentences available for this term.\n\n")
            continue
        cands = _candidate_wordings(ex, background)
        if cands:
            L.append(f"Candidate {other_name} wordings, ranked by keyness against ")
            L.append("all counterpart sentences (count in brackets):\n\n")
            L.append(", ".join(f"`{w}` ({c})" for w, c in cands) + "\n\n")
        L.append(f"Paired examples ({min(len(ex), MAX_EXAMPLES)} of {len(ex)}):\n\n")
        for own, other in ex[:MAX_EXAMPLES]:
            L.append(f"- **{own_name}:** {own.strip()}\n")
            L.append(f"  **{other_name}:** {other.strip()}\n\n")

    out = reports / "stance_lexicon_evidence.md"
    out.write_text("".join(L), encoding="utf-8")
    print(f"Terms audited: {len(terms)}  ({len(gap_terms)} with a gap >= {GAP_THRESHOLD})")
    print(f"hawkish totals MT {tot_h_mt} vs NRB {tot_h_hu}")
    print(f"dovish  totals MT {tot_d_mt} vs NRB {tot_d_hu}")
    print(f"Evidence report: {out}")
    print(f"Per-document counts: {reports / 'stance_lexicon_counts.csv'}")


if __name__ == "__main__":
    main()
