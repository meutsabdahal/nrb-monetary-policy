"""Check the frozen instruments on IndicTrans2 translations of the Nepali originals.

An optional robustness check only, never an input to main results. Extracts every
Nepali PDF and audits it as Devanagari; any document whose extraction cannot be used
stops the run before anything is translated. Then, only when every instrument is
frozen (the stance lexicon, with the English stance scores made with it; the LM scores
and dictionary; the FinBERT scores), translates the Nepali sentences to English with
IndicTrans2 (cached), segments the translation with the English rules, scores it with
the same instruments and compares each measure with the English original. Results are
reported as they are; there is no pass or fail. Statements marked unavailable in the
registry are skipped and named once. The translations have no section labels, so the
comparison is of whole documents and needs scoring_scope: document (nrbnlp.scope); the
audit runs in either scope.
"""

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

from nrbnlp import finbert
from nrbnlp.config import load_config
from nrbnlp.extraction import extract_pdf
from nrbnlp.lm_scoring import load_dictionary, may_month_rule, score
from nrbnlp.mt_check import SOURCES, compare, summary_markdown
from nrbnlp.registry import read_registry, unavailable_line, unavailable_statements
from nrbnlp.scope import scope_of, scoped, scoped_path
from nrbnlp.segmentation import segment_text
from nrbnlp.stance import document_scores, load_lexicon
from nrbnlp.translation import (
    audit_problems,
    cache_key,
    devanagari_audit,
    english_text,
    load_translator,
    nepali_paragraphs,
    translate,
)

SHOWN = [
    "measure",
    "n",
    "mean_abs_diff",
    "median_diff",
    "wilcoxon_p_diagnostic",
    "pearson_r",
    "spearman_rho",
    "spearman_note",
    "resolution_ratio",
]


def instruments(config) -> tuple[dict, list[str]]:
    """The frozen instruments and English scores, or every reason they are not ready."""
    ready, problems = {}, []
    if scope_of(config.values) != "document":
        problems.append(
            "the translations have no section labels, so the comparison is of whole "
            "documents: run with scoring_scope: document"
        )
    stance = config.values["stance"]
    lexicon = load_lexicon(config.path(stance["lexicon"]), stance)
    scores_path = scoped_path(config, stance["scores"])
    if not lexicon.entries or not lexicon.frozen:
        problems.append(f"{stance['lexicon']} is not final: it needs terms and frozen: true")
    elif not scores_path.is_file():
        problems.append(f"{scores_path.name} not found: run scripts/09_stance_oos.py first")
    else:
        scores = pd.read_csv(scores_path, dtype={"lexicon_sha256": str})
        if (scores["lexicon_sha256"] != lexicon.digest).any():
            problems.append(
                f"English stance scores were made with a lexicon other than {lexicon.digest}"
            )
        ready["lexicon"], ready["stance"] = lexicon, scores
    lm = config.values["lm"]
    lm_path = scoped_path(config, lm["path"])
    if lm_path.is_file() and config.path(lm["dictionary"]).is_file():
        ready["dictionary"] = load_dictionary(
            config.path(lm["dictionary"]), positive_years_only=lm["positive_years_only"]
        )
        ready["may_month"] = may_month_rule(lm)
        ready["lm"] = pd.read_csv(lm_path)
    else:
        problems.append(
            f"LM scores or dictionary missing ({lm['path']}): run scripts/06_score_lm.py"
        )
    settings = config.values["finbert"]
    finbert_path = scoped_path(config, settings["path"])
    if finbert_path.is_file():
        ready["finbert"] = pd.read_csv(finbert_path)
    else:
        problems.append(f"{settings['path']} not found: run scripts/08_score_finbert.py")
    return ready, problems


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", type=Path, default=Path("config/config.yaml"))
    args = parser.parse_args()

    config = load_config(args.config)
    settings, segmentation = config.values["mt"], config.values["segmentation"]
    interim = config.path(config.values["paths"]["interim"])
    interim.mkdir(parents=True, exist_ok=True)
    _, registry = read_registry(config.path(config.values["registry"]["path"]))
    unavailable = unavailable_statements(registry)
    registry = [row for row in registry if row["doc_id"] not in unavailable]
    print(f"config {config.digest()}")
    if unavailable:
        print(unavailable_line(unavailable))

    # 1. Extract and audit every Nepali PDF; any unusable extraction stops the run.
    audits, texts, missing, stopped = [], {}, [], {}
    for row in registry:
        doc_id, pdf = row["doc_id"], config.path(row["ne_pdf"] or "")
        if not row["ne_pdf"] or not pdf.is_file():
            missing.append(doc_id)
            continue
        text, report = extract_pdf(pdf, config.values["extraction"]["min_upright_share"])
        audit = devanagari_audit(text, settings["min_devanagari_share"])
        problems = audit_problems(
            audit, settings["min_devanagari_share"], settings["max_replacement_share"]
        )
        (interim / settings["text_name"].format(doc_id=doc_id)).write_text(text, encoding="utf-8")
        report_path = interim / settings["report_name"].format(doc_id=doc_id)
        report_path.write_text(
            json.dumps({**report, "devanagari_audit": audit, "problems": problems}, indent=2)
            + "\n",
            encoding="utf-8",
        )
        audits.append({"doc_id": doc_id, **audit, "problems": "; ".join(problems)})
        texts[doc_id] = text
        if problems:
            stopped[doc_id] = problems
        print(
            f"{doc_id}: Devanagari share {audit['devanagari_share']:.4f}, replacement share "
            f"{audit['replacement_share']:.5f}, {audit['pages_below_min_share']} of "
            f"{audit['pages']} pages below the share"
        )
    audit_table = pd.DataFrame(audits)
    audit_out = config.path(settings["audit_report"])
    audit_out.parent.mkdir(parents=True, exist_ok=True)
    audit_table.to_csv(audit_out, index=False, lineterminator="\n")
    if missing:
        print(f"no Nepali PDF, left out: {', '.join(missing)}")
    print(f"wrote {settings['audit_report']}")
    if stopped:
        print(f"stopped: {len(stopped)} extractions cannot be used, nothing is translated",
              file=sys.stderr)  # fmt: skip
        for doc_id, problems in stopped.items():
            print(f"  {doc_id}: {'; '.join(problems)}", file=sys.stderr)
        return 1

    # 2. Nothing is translated until every instrument is frozen.
    ready, problems = instruments(config)
    if problems:
        print("stopped before translation: the instruments are not ready", file=sys.stderr)
        for problem in problems:
            print(f"  {problem}", file=sys.stderr)
        return 1

    # 3. Translate (cached), segment with the English rules and score.
    loaded: dict[str, tuple] = {}

    def translator(sentences):
        if "mt" not in loaded:
            loaded["mt"] = load_translator(settings["model"], settings["revision"])
        return translate(sentences, *loaded["mt"], settings)

    fb = config.values["finbert"]

    def classifier(sentences):
        if "finbert" not in loaded:
            loaded["finbert"] = finbert.load_model(fb["model"], fb["revision"])
        return finbert.classify(sentences, *loaded["finbert"], fb["batch_size"], fb["max_length"])

    rows = []
    for doc_id, text in texts.items():
        paragraphs = nepali_paragraphs(
            text,
            segmentation["min_prose_words"],
            segmentation["header_footer_lines"],
            segmentation["min_running_pages"],
        )
        sentences = [s for paragraph in paragraphs for s in paragraph]
        key = cache_key(settings, sentences)
        cache = interim / settings["cache_name"].format(doc_id=doc_id)
        results, _ = finbert.cached_classify(sentences, cache, key, translator)
        english, i = [], 0
        for paragraph in paragraphs:
            english.append([r["text"] for r in results[i : i + len(paragraph)]])
            i += len(paragraph)
        mt_text = english_text(english)
        (interim / settings["mt_text_name"].format(doc_id=doc_id)).write_text(
            mt_text, encoding="utf-8"
        )
        segments = segment_text(
            mt_text,
            segmentation["protected_abbreviations"],
            segmentation["min_prose_words"],
            segmentation["status_phrases"],
        )
        prose = [s.text for s in segments if s.is_prose]
        fb_key = finbert.cache_key(fb["model"], fb["revision"], fb["batch_size"],
                                   fb["max_length"], prose)  # fmt: skip
        fb_cache = interim / settings["finbert_cache_name"].format(doc_id=doc_id)
        fb_results, _ = finbert.cached_classify(prose, fb_cache, fb_key, classifier)
        rows.append(
            {
                "doc_id": doc_id,
                "nepali_sentences": len(sentences),
                **document_scores(((s.text, s.is_prose) for s in segments), ready["lexicon"]),
                **score(prose, ready["dictionary"], may_month=ready["may_month"]),
                **finbert.document_scores(prose, fb_results),
            }
        )
    translated = pd.DataFrame(rows)
    names = {key: scoped(settings[key], scope_of(config.values)) for key in ("scores", "report",
             "summary")}  # fmt: skip
    scores_out = config.path(names["scores"])
    scores_out.parent.mkdir(parents=True, exist_ok=True)
    translated.to_csv(scores_out, index=False, lineterminator="\n")

    # 4. Compare each measure with the English original.
    originals = {
        "stance": ready["stance"].set_index("doc_id"),
        "lm": ready["lm"].set_index("doc_id"),
        "finbert": ready["finbert"].set_index("doc_id"),
    }
    by_doc = translated.set_index("doc_id")
    table = []
    for measure in settings["measures"]:
        english_values = originals[SOURCES[measure]][measure]
        docs = [d for d in by_doc.index if d in english_values.index]
        table.append(
            {
                "measure": measure,
                **compare(
                    [float(english_values[d]) for d in docs],
                    [float(by_doc.at[d, measure]) for d in docs],
                ),
            }
        )
    table = pd.DataFrame(table)
    report = config.path(names["report"])
    report.parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(report, index=False, lineterminator="\n")
    context = [
        f"Written {datetime.now().astimezone():%Y-%m-%d %H:%M %z} by scripts/13_mt_check.py; "
        f"config `{config.digest()}`, lexicon sha256 `{ready['lexicon'].digest}` (frozen).",
        f"Model {settings['model']} at {settings['revision'][:12]}, {settings['src_lang']} to "
        f"{settings['tgt_lang']}, {settings['num_beams']} beams, CPU.",
        f"{len(translated)} documents translated; no Nepali PDF: {', '.join(missing) or 'none'}.",
    ]
    summary = config.path(names["summary"])
    summary.write_text(summary_markdown(table, audit_table, context), encoding="utf-8")
    print(table[SHOWN].to_string(index=False, float_format="{:.4f}".format))
    print(f"wrote {', '.join(names.values())}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
