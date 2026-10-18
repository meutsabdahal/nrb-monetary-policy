"""Sensitivity of the H1 primary result to the R4 window, to each term, and to R1.

Without editing the frozen lexicon file, reruns the step 5.1 primary result (each
measure against the policy rate level, overall and within each rate_type era) with the
direction window at each configured value, with each term dropped in turn, and with the
withheld_by_r1 terms added back, and reports the primary correlation under each variant
in one table, with the five drops that change it most.

The variants score lexicon_test documents with lexicons other than the frozen one, an
exception to AGENTS.md section 6, so the script refuses unless the user has set
sensitivity.allow_held_out_variants to true. It also refuses unless the lexicon is
frozen, the stance scores were made with it and its rescoring reproduces them, and,
only then, unless the registry's rate facts are filled in. Statements marked
unavailable in the registry are skipped and named once.
"""

import argparse
import hashlib
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd
import yaml

from nrbnlp.config import load_config
from nrbnlp.h1 import registry_facts
from nrbnlp.registry import read_registry, unavailable_line, unavailable_statements
from nrbnlp.sensitivity import (
    add_back_variant,
    baseline,
    drop_variants,
    largest_drops,
    primary,
    score_documents,
    summary_markdown,
    window_variants,
    with_changes,
)
from nrbnlp.stance import VERSIONS, load_lexicon, versioned

# Rescoring with the frozen lexicon must reproduce these, in both versions (S12).
CHECKED = ["prose_segments"] + [
    versioned(name, version)
    for version in VERSIONS
    for name in ("hawkish_hits", "dovish_hits", "negated_hits")
]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", type=Path, default=Path("config/config.yaml"))
    args = parser.parse_args()

    config = load_config(args.config)
    stance, settings = config.values["stance"], config.values["sensitivity"]
    lexicon_path = config.path(stance["lexicon"])
    before = hashlib.sha256(lexicon_path.read_bytes()).hexdigest()
    lexicon = load_lexicon(lexicon_path, stance)

    # Nothing about rates is read until the lexicon, the permission and the scores check out.
    if not lexicon.entries or not lexicon.frozen:
        print(f"{stance['lexicon']} is not final: it needs terms and frozen: true", file=sys.stderr)
        return 1
    if settings.get("allow_held_out_variants") is not True:
        print(
            "sensitivity.allow_held_out_variants is not true: the variants would score "
            "lexicon_test documents with lexicons other than the frozen one (AGENTS.md "
            "section 6); only the user can allow it",
            file=sys.stderr,
        )
        return 1
    scores_path = config.path(stance["scores"])
    if not scores_path.is_file():
        print(f"{stance['scores']} not found: run scripts/09_stance_oos.py first", file=sys.stderr)
        return 1
    saved = pd.read_csv(scores_path, dtype={"lexicon_sha256": str})
    if (saved["lexicon_sha256"] != lexicon.digest).any():
        print(
            f"stance scores were made with a lexicon other than {lexicon.digest}", file=sys.stderr
        )
        return 1

    interim = config.path(config.values["paths"]["interim"])
    name = config.values["segmentation"]["segments_name"]
    segments = {}
    for doc_id in saved["doc_id"]:
        frame = pd.read_parquet(interim / name.format(doc_id=doc_id), columns=["text", "is_prose"])
        segments[doc_id] = list(zip(frame["text"], frame["is_prose"], strict=True))
    base = baseline(lexicon)
    base_scores = score_documents(segments, lexicon)
    merged = base_scores.merge(saved, on="doc_id", suffixes=("", "_saved"))
    differ = [c for c in CHECKED if not (merged[c] == merged[f"{c}_saved"]).all()]
    if len(merged) != len(saved) or differ:
        print(
            f"rescoring with the frozen lexicon does not reproduce {stance['scores']} "
            f"({', '.join(differ) or 'documents'}); rerun 09 or the segmentation",
            file=sys.stderr,
        )
        return 1

    _, registry = read_registry(config.path(config.values["registry"]["path"]))
    unavailable = unavailable_statements(registry)
    if unavailable:
        print(unavailable_line(unavailable))
    facts, problems = registry_facts(registry, list(saved["doc_id"]))
    if problems:
        print(f"registry rate facts are not ready ({len(problems)}):", file=sys.stderr)
        for problem in problems:
            print(f"  {problem}", file=sys.stderr)
        return 1

    values = yaml.safe_load(lexicon_path.read_bytes())
    candidates = {
        c["term"]: c["forms"]
        for c in yaml.safe_load(config.path(stance["candidates"]).read_text(encoding="utf-8"))[
            "terms"
        ]
    }
    variants = [*window_variants(lexicon, settings["windows"]), *drop_variants(lexicon)]
    skipped = {}
    added = add_back_variant(values, stance, lexicon.digest, candidates)
    if isinstance(added, str):
        skipped["withheld_by_r1 added back"] = added
    else:
        variants.append(added)

    base_rows = primary(base_scores, facts)
    tables = [with_changes(base_rows, base_rows).assign(label=base.label, kind=base.kind,
                                                        detail=base.detail)]  # fmt: skip
    for variant in variants:
        rows = primary(score_documents(segments, variant.lexicon), facts)
        tables.append(
            with_changes(rows, base_rows).assign(
                label=variant.label, kind=variant.kind, detail=variant.detail
            )
        )
    table = pd.concat(tables, ignore_index=True)
    first = ["label", "kind", "detail"]
    table = table[first + [c for c in table.columns if c not in first]]
    out = config.path(settings["table"])
    out.parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(out, index=False, lineterminator="\n")

    drops = largest_drops(table, settings["top_drops"])
    chosen = [base.label]
    chosen += [v.label for v in variants if v.kind == "window"]
    chosen += drops
    chosen += [v.label for v in variants if v.kind == "add_back"]
    context = [
        f"Written {datetime.now().astimezone():%Y-%m-%d %H:%M %z} by scripts/14_sensitivity.py; "
        f"config `{config.digest()}`, frozen lexicon sha256 `{lexicon.digest}`.",
        f"{len(segments)} documents; {sum(v.kind == 'drop' for v in variants)} terms dropped one "
        f"at a time, of which the {len(drops)} with the largest change are shown (all are in "
        f"`{settings['table']}`).",
        "The window variants also move the anchor window, which shares R4's window_tokens.",
        "Every measure is reported in two versions (S12): all terms, and excluding rate "
        "terms (names ending in _excluding_rate_terms), scored again without the rate_term "
        f"entries ({', '.join(e.term for e in lexicon.entries if e.rate_term) or 'none'}).",
    ]
    summary = config.path(settings["summary"])
    summary.write_text(summary_markdown(table, chosen, skipped, context), encoding="utf-8")

    after = hashlib.sha256(lexicon_path.read_bytes()).hexdigest()
    if after != before:
        print(f"{stance['lexicon']} changed during the run", file=sys.stderr)
        return 1
    print(f"config {config.digest()}, lexicon {lexicon.digest} (file unchanged)")
    shown = table[table["label"].isin(chosen)]
    print(shown[["label", "group", "measure", "spearman_rho", "spearman_change"]].to_string(
        index=False, float_format="{:.3f}".format))  # fmt: skip
    for label, reason in skipped.items():
        print(f"{label}: not built: {reason}")
    print(f"wrote {settings['table']} and {settings['summary']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
