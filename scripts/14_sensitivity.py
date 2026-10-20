"""Sensitivity of the H1 primary result to the R4 window and to each term.

Without editing the frozen lexicon file, reruns the step 5.1 primary result (each
measure against the policy rate level, overall and within each rate_type era) under the
variants that sensitivity.variants lists (decision 11): the direction window at each
configured value (window), and each term dropped in turn (drop_one). Reports the
primary correlation under each variant in one table per stance version, with the drops
that change it most.

The variants score lexicon_test documents with lexicons other than the frozen one, an
exception to AGENTS.md section 6, so the script refuses unless the user has set
sensitivity.allow_held_out_variants to true. It also refuses unless the lexicon is
frozen, the stance scores were made with it and its rescoring reproduces them, and,
only then, unless the registry's rate facts are filled in. Statements marked
unavailable in the registry are skipped and named once. Documents are scored on the
prose segments in the configured scoring_scope (nrbnlp.scope), and the outputs of that
scope are read and written, named for it when it is not the primary one.

In the primary scope, the table also has the step 4.2 check: the H1 primary result on the
document-scope stance scores that scripts/09_stance_oos.py saved, with its change from
the body. They must have been made with the frozen lexicon, and rescoring must reproduce
them, or the script refuses; without them the row is left out and the summary says so.
"""

import argparse
import hashlib
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

from nrbnlp.config import load_config
from nrbnlp.h1 import registry_facts
from nrbnlp.registry import read_registry, unavailable_line, unavailable_statements
from nrbnlp.scope import PRIMARY_SCOPE, SCOPE_COLUMNS, SCOPES, in_scope, scope_of, scoped
from nrbnlp.sensitivity import (
    LEXICON_KINDS,
    SCOPE_LABEL,
    VARIANT_KINDS,
    baseline,
    build_variants,
    largest_drops,
    primary,
    scope_rows,
    score_documents,
    summary_markdown,
    with_changes,
)
from nrbnlp.stance import VERSIONS, load_lexicon, versioned

# Rescoring with the frozen lexicon must reproduce these, in both versions (S12).
CHECKED = ["prose_segments"] + [
    versioned(name, version)
    for version in VERSIONS
    for name in ("hawkish_hits", "dovish_hits", "negated_hits")
]


def unreproduced(rescored: pd.DataFrame, saved: pd.DataFrame) -> list[str]:
    """The CHECKED columns that rescoring does not reproduce, or ["documents"]."""
    merged = rescored.merge(saved, on="doc_id", suffixes=("", "_saved"))
    differ = [c for c in CHECKED if not (merged[c] == merged[f"{c}_saved"]).all()]
    return differ if len(merged) == len(saved) else differ or ["documents"]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", type=Path, default=Path("config/config.yaml"))
    args = parser.parse_args()

    config = load_config(args.config)
    stance, settings = config.values["stance"], config.values["sensitivity"]
    unknown = [name for name in settings["variants"] if name not in VARIANT_KINDS]
    if unknown:
        print(f"sensitivity.variants lists unknown variants: {', '.join(unknown)} "
              f"(known: {', '.join(VARIANT_KINDS)})", file=sys.stderr)  # fmt: skip
        return 1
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
    scope = scope_of(config.values)
    names = {key: scoped(settings[key], scope) for key in ("table", "summary")}
    scores_name = scoped(stance["scores"], scope)
    scores_path = config.path(scores_name)
    if not scores_path.is_file():
        print(f"{scores_name} not found: run scripts/09_stance_oos.py first", file=sys.stderr)
        return 1
    saved = pd.read_csv(scores_path, dtype={"lexicon_sha256": str})
    if (saved["lexicon_sha256"] != lexicon.digest).any():
        print(
            f"stance scores were made with a lexicon other than {lexicon.digest}", file=sys.stderr
        )
        return 1

    interim = config.path(config.values["paths"]["interim"])
    name = config.values["segmentation"]["segments_name"]
    frames = {
        doc_id: pd.read_parquet(interim / name.format(doc_id=doc_id), columns=SCOPE_COLUMNS)
        for doc_id in saved["doc_id"]
    }
    segments = {
        doc_id: list(zip(frame["text"], in_scope(frame, scope), strict=True))
        for doc_id, frame in frames.items()
    }
    base = baseline(lexicon)
    base_scores = score_documents(segments, lexicon)
    differ = unreproduced(base_scores, saved)
    if differ:
        print(
            f"rescoring with the frozen lexicon does not reproduce {scores_name} "
            f"({', '.join(differ)}); rerun 09 or the segmentation",
            file=sys.stderr,
        )
        return 1

    # The step 4.2 check beside the primary scope: the other scope's saved scores, if any.
    other, other_scope, other_name = None, "", ""
    if scope == PRIMARY_SCOPE:
        other_scope = next(s for s in SCOPES if s != PRIMARY_SCOPE)
        other_name = scoped(stance["scores"], other_scope)
        if config.path(other_name).is_file():
            other = pd.read_csv(config.path(other_name), dtype={"lexicon_sha256": str})
            rescored = score_documents(
                {
                    doc_id: list(zip(frame["text"], in_scope(frame, other_scope), strict=True))
                    for doc_id, frame in frames.items()
                },
                lexicon,
            )
            problems = unreproduced(rescored, other)
            if (other["lexicon_sha256"] != lexicon.digest).any():
                problems.append(f"lexicon other than {lexicon.digest}")
            if set(other["scoring_scope"]) != {other_scope}:
                problems.append(f"scoring_scope other than {other_scope}")
            if set(other["doc_id"]) != set(saved["doc_id"]):
                problems.append(f"documents other than those of {scores_name}")
            if problems:
                print(
                    f"{other_name} does not match the frozen lexicon in the {other_scope} "
                    f"scope ({', '.join(problems)}); rerun 09 with scoring_scope {other_scope}",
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

    variants = build_variants(lexicon, settings["variants"], settings["windows"])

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
    if other is not None:
        tables.append(scope_rows(other, facts, base_rows, other_scope))
    table = pd.concat(tables, ignore_index=True)
    first = ["label", "kind", "detail"]
    table = table[first + [c for c in table.columns if c not in first]]
    out = config.path(names["table"])
    out.parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(out, index=False, lineterminator="\n")

    drops = largest_drops(table, settings["top_drops"])
    chosen = [base.label] + ([SCOPE_LABEL] if other is not None else [])
    chosen += [v.label for v in variants if v.kind == "window"]
    chosen += drops
    context = [
        f"Written {datetime.now().astimezone():%Y-%m-%d %H:%M %z} by scripts/14_sensitivity.py; "
        f"config `{config.digest()}`, frozen lexicon sha256 `{lexicon.digest}`.",
        f"{len(segments)} documents; {sum(v.kind == 'drop' for v in variants)} terms dropped one "
        f"at a time, of which the {len(drops)} with the largest change are shown (all are in "
        f"`{names['table']}`).",
        f"Variants (sensitivity.variants): {', '.join(settings['variants'])}. Built here: "
        + (
            ", ".join(n for n in settings["variants"] if VARIANT_KINDS[n] in LEXICON_KINDS)
            or "none"
        )
        + "; an H2 variant runs next to the H2 primary result instead. The variant that "
        "added the withheld_by_r1 terms back was dropped (decision 11).",
        "The window variants also move the anchor window, which shares R4's window_tokens.",
        f"Scoring scope: {scope} (nrbnlp.scope; scoring_scope in config).",
        *(
            [
                f"{SCOPE_LABEL}: the H1 primary result on `{other_name}`, the frozen lexicon's "
                f"scores of every prose segment (09 with scoring_scope {other_scope}, the step "
                "4.2 check), with its change from the body; rescoring reproduces them."
                if other is not None
                else f"{SCOPE_LABEL}: not shown, because `{other_name}` does not exist (run 09 "
                f"with scoring_scope {other_scope})."
            ]
            if scope == PRIMARY_SCOPE
            else []
        ),
        "Every measure is reported in two versions (S12): all terms, and excluding rate "
        "terms (names ending in _excluding_rate_terms), scored again without the rate_term "
        f"entries ({', '.join(e.term for e in lexicon.entries if e.rate_term) or 'none'}).",
    ]
    summary = config.path(names["summary"])
    summary.write_text(summary_markdown(table, chosen, context), encoding="utf-8")

    after = hashlib.sha256(lexicon_path.read_bytes()).hexdigest()
    if after != before:
        print(f"{stance['lexicon']} changed during the run", file=sys.stderr)
        return 1
    print(f"config {config.digest()}, lexicon {lexicon.digest} (file unchanged)")
    shown = table[table["label"].isin(chosen)]
    print(shown[["label", "group", "measure", "spearman_rho", "spearman_change"]].to_string(
        index=False, float_format="{:.3f}".format))  # fmt: skip
    print(f"wrote {names['table']} and {names['summary']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
