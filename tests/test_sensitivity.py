"""Tests for the sensitivity of the H1 primary result: variants built in memory, their
scoring, the largest changes, the summary table and the script's refusals, on synthetic
documents and rates only."""

import copy
import hashlib
import importlib.util
import sys
from pathlib import Path

import pandas as pd
import pytest
import yaml

from nrbnlp.h1 import registry_facts
from nrbnlp.registry import COLUMNS, write_registry
from nrbnlp.sensitivity import (
    SCOPE_LABEL,
    baseline,
    build_variants,
    drop_variants,
    largest_drops,
    primary,
    score_documents,
    summary_markdown,
    window_variants,
    with_changes,
)
from nrbnlp.stance import VERSIONS, document_scores, lexicon_from_values, load_lexicon
from test_stance import SETTINGS, TERMS

VALUES = {"rules": [{"id": "R4", "window_tokens": 12}], "frozen": True, "terms": TERMS}
LEXICON = lexicon_from_values(VALUES, SETTINGS, digest="frozen123456")
# The CRR and "raised" are 10 tokens apart: inside a window of 12 or 16, outside 8.
FAR = "The CRR one two three four five six seven eight nine raised."


def test_window_variants_change_only_the_window():
    variants = window_variants(LEXICON, [8, 12, 16])
    assert [v.label for v in variants] == ["window 8", "window 12 (frozen)", "window 16"]
    assert [v.lexicon.window for v in variants] == [8, 12, 16]
    assert len({v.lexicon.digest for v in variants}) == 3
    assert all(v.lexicon.entries == LEXICON.entries for v in variants)
    assert LEXICON.window == 12  # the frozen lexicon itself is untouched


def test_the_window_decides_whether_a_distant_direction_word_pairs():
    hits = {
        v.lexicon.window: score_documents({"d": [(FAR, True)]}, v.lexicon).at[0, "hawkish_hits"]
        for v in window_variants(LEXICON, [8, 12, 16])
    }
    assert hits == {8: 0, 12: 1, 16: 1}


def test_drop_variants_leave_out_each_term_once():
    variants = drop_variants(LEXICON)
    assert len(variants) == len(TERMS)
    assert {v.detail for v in variants} == {t["term"] for t in TERMS}
    without = next(v for v in variants if v.detail == "cash reserve ratio")
    assert "cash reserve ratio" not in {e.term for e in without.lexicon.entries}
    segments = {"d": [("The CRR was raised this year.", True)]}
    assert score_documents(segments, LEXICON).at[0, "hawkish_hits"] == 1
    assert score_documents(segments, without.lexicon).at[0, "hawkish_hits"] == 0


def test_only_the_configured_variants_are_built():
    both = build_variants(LEXICON, ["window", "drop_one"], [8, 12, 16])
    assert [v.kind for v in both] == ["window"] * 3 + ["drop"] * len(TERMS)
    assert [v.kind for v in build_variants(LEXICON, ["drop_one"], [8])] == ["drop"] * len(TERMS)
    # The add-back variant is gone (decision 11).
    with pytest.raises(ValueError, match="add_back"):
        build_variants(LEXICON, ["window", "add_back"], [8])


def test_largest_drops_rank_by_the_biggest_intensity_change():
    rows = []
    for label, changes in {
        "a": (0.1, -0.5),
        "b": (0.3, 0.2),
        "c": (0.05, None),
        "d": (0.9, 0.0),
    }.items():
        for measure, change in zip(("hawkish_intensity", "dovish_intensity"), changes, strict=True):
            value = change if change is not None else float("nan")
            rows.append(
                {"label": label, "kind": "drop", "measure": measure, "spearman_change": value}
            )
        # A large change in the secondary measure never counts.
        rows.append(
            {"label": label, "kind": "drop", "measure": "net_stance", "spearman_change": 5.0}
        )
    rows.append(
        {"label": "w", "kind": "window", "measure": "hawkish_intensity", "spearman_change": 9.0}
    )
    assert largest_drops(pd.DataFrame(rows), 3) == ["d", "a", "b"]


FACTS = [
    ("mp_a", "2070/71", "5.0", "bank_rate", "0", "hold"),
    ("mp_b", "2071/72", "6.0", "bank_rate", "100", "hike"),
    ("mp_c", "2072/73", "7.0", "bank_rate", "100", "hike"),
    ("mp_d", "2073/74", "4.0", "repo_rate", "-300", "cut"),
    ("mp_e", "2074/75", "4.5", "repo_rate", "50", "hike"),
    ("mp_f", "2075/76", "5.5", "repo_rate", "100", "hike"),
]
SENTENCES = {
    "near": "The CRR was raised to curb demand pressures today.",
    "far": FAR,
    "tight": "Monetary tightening continued through the year as planned.",
    "cut": "The CRR was cut to support growth this year.",
    "ease": "Monetary easing continued with ample liquidity this year.",
    "filler": "Growth remained steady during the review year overall.",
}
DOCUMENTS = {
    "mp_a": ["near", "filler", "filler", "cut", "filler", "filler"],
    "mp_b": ["near", "far", "filler", "filler", "filler", "filler"],
    "mp_c": ["near", "far", "tight", "filler", "filler", "filler"],
    "mp_d": ["cut", "ease", "filler", "filler", "filler", "filler"],
    "mp_e": ["far", "cut", "filler", "filler", "filler", "filler"],
    "mp_f": ["near", "tight", "filler", "filler", "filler", "filler"],
}


def registry_rows(**blank) -> list[dict[str, str]]:
    rows = []
    for doc_id, fy, rate, kind, change, direction in FACTS:
        row = dict.fromkeys(COLUMNS, "")
        row.update(doc_id=doc_id, fy_bs=fy, policy_rate=rate, rate_type=kind,
                   rate_change_bp=change, rate_direction=direction)  # fmt: skip
        row.update(blank.get(doc_id, {}))
        rows.append(row)
    return rows


def segments() -> dict[str, list[tuple[str, bool]]]:
    return {d: [(SENTENCES[k], True) for k in keys] for d, keys in DOCUMENTS.items()}


def test_primary_rows_and_changes_from_the_baseline():
    facts, problems = registry_facts(registry_rows(), list(DOCUMENTS))
    assert problems == []
    base = primary(score_documents(segments(), LEXICON), facts)
    assert set(base["group"]) == {"all_documents", "bank_rate 2070/71 to 2072/73",
                                  "repo_rate 2073/74 to 2075/76"}  # fmt: skip
    assert (with_changes(base, base)["spearman_change"].dropna() == 0).all()
    narrow = window_variants(LEXICON, [8])[0].lexicon
    changed = with_changes(primary(score_documents(segments(), narrow), facts), base)
    assert changed["spearman_change"].abs().max() > 0


def test_summary_has_one_table_per_version_with_a_row_per_variant():
    facts, _ = registry_facts(registry_rows(), list(DOCUMENTS))
    base_rows = primary(score_documents(segments(), LEXICON), facts)
    b = baseline(LEXICON)
    tables = [with_changes(base_rows, base_rows).assign(label=b.label, kind=b.kind, detail="")]
    for v in window_variants(LEXICON, [8]):
        rows = primary(score_documents(segments(), v.lexicon), facts)
        tables.append(with_changes(rows, base_rows).assign(label=v.label, kind=v.kind, detail=""))
    table = pd.concat(tables, ignore_index=True)
    text = summary_markdown(table, [b.label, "window 8"], [])
    assert [line for line in text.splitlines() if line.startswith("## ")] == [
        f"## {version}" for version in VERSIONS
    ]
    for version, block in zip(VERSIONS, text.split("\n## ")[1:], strict=True):
        rows = [line for line in block.splitlines() if line.startswith("| ")]
        assert rows[0].startswith("| variant | all_documents **pooled**: hawkish_intensity")
        # Each header names its version's measures only.
        assert ("_excluding_rate_terms" in rows[0]) == (version != VERSIONS[0])
        # The separator line starts "|---", so rows holds the header and one row per variant.
        assert [r.split(" | ")[0] for r in rows[1:]] == [
            "| frozen lexicon",
            "| window 8",
        ]
        assert "(+" in rows[2] or "(-" in rows[2]


# The script, end to end, on a temporary project.


def load_script():
    path = Path(__file__).parent.parent / "scripts" / "14_sensitivity.py"
    spec = importlib.util.spec_from_file_location("sensitivity_script", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def make_project(
    root: Path, frozen: bool = True, allow: bool = True, variants=("window", "drop_one"), **blank
) -> Path:
    for folder in ("config", "interim", "processed"):
        (root / folder).mkdir()
    values = copy.deepcopy(VALUES)
    values["frozen"] = frozen
    (root / "lexicon.yaml").write_text(yaml.safe_dump(values, allow_unicode=True), encoding="utf-8")
    lexicon = load_lexicon(root / "lexicon.yaml", SETTINGS)
    rows = []
    for doc_id, segs in segments().items():
        # One numbered paragraph in one section: the body is every prose segment.
        pd.DataFrame({"doc_id": doc_id, "seg_id": range(1, len(segs) + 1),
                      "para_id": pd.array([1] * len(segs), dtype="Int64"),
                      "text": [t for t, _ in segs], "is_prose": True,
                      "section_id": pd.array([1] * len(segs), dtype="Int64"),
                      "section": "Monetary Policy Stance"}).to_parquet(
            root / "interim" / f"{doc_id}.segments.parquet", index=False)  # fmt: skip
        rows.append({"doc_id": doc_id, "split": "lexicon_test", **document_scores(segs, lexicon)})
    pd.DataFrame(rows).to_csv(root / "processed" / "stance_scores.csv", index=False)
    write_registry(registry_rows(**blank), root / "registry.csv")
    config_values = {
        "paths": {"interim": "interim"},
        "scoring_scope": "body",
        "segmentation": {"segments_name": "{doc_id}.segments.parquet"},
        "registry": {"path": "registry.csv"},
        "stance": {
            "lexicon": "lexicon.yaml",
            "scores": "processed/stance_scores.csv",
            **SETTINGS,
        },  # fmt: skip
        "sensitivity": {
            "windows": [8, 12, 16],
            "variants": list(variants),
            "top_drops": 5,
            "allow_held_out_variants": allow,
            "table": "reports/sensitivity.csv",
            "summary": "reports/sensitivity.md",
        },  # fmt: skip
    }
    config = root / "config" / "config.yaml"
    config.write_text(yaml.safe_dump(config_values), encoding="utf-8")
    return config


def run(monkeypatch, config: Path, script=None) -> int:
    monkeypatch.setattr(sys, "argv", ["14_sensitivity.py", "--config", str(config)])
    return (script or load_script()).main()


def refusing_registry(monkeypatch):
    script = load_script()

    def refuse(path):
        raise AssertionError("the registry was read")

    monkeypatch.setattr(script, "read_registry", refuse)
    return script


def test_script_refuses_an_unfrozen_lexicon_before_reading_rates(tmp_path, monkeypatch, capsys):
    config = make_project(tmp_path, frozen=False)
    assert run(monkeypatch, config, refusing_registry(monkeypatch)) == 1
    assert "frozen: true" in capsys.readouterr().err


def test_script_needs_the_users_permission_for_held_out_variants(tmp_path, monkeypatch, capsys):
    config = make_project(tmp_path, allow=False)
    assert run(monkeypatch, config, refusing_registry(monkeypatch)) == 1
    assert "allow_held_out_variants is not true" in capsys.readouterr().err


def test_script_refuses_scores_its_rescoring_cannot_reproduce(tmp_path, monkeypatch, capsys):
    config = make_project(tmp_path)
    path = tmp_path / "processed" / "stance_scores.csv"
    frame = pd.read_csv(path)
    frame.loc[0, "hawkish_hits"] += 1
    frame.to_csv(path, index=False)
    assert run(monkeypatch, config, refusing_registry(monkeypatch)) == 1
    assert "does not reproduce" in capsys.readouterr().err


def test_script_refuses_blank_rates(tmp_path, monkeypatch, capsys):
    config = make_project(tmp_path, mp_c={"policy_rate": ""})
    assert run(monkeypatch, config) == 1
    assert "mp_c: policy_rate is blank" in capsys.readouterr().err
    assert not (tmp_path / "reports").exists()


def test_script_reports_every_variant_and_never_edits_the_lexicon(tmp_path, monkeypatch, capsys):
    config = make_project(tmp_path)
    before = hashlib.sha256((tmp_path / "lexicon.yaml").read_bytes()).hexdigest()
    assert run(monkeypatch, config) == 0
    assert hashlib.sha256((tmp_path / "lexicon.yaml").read_bytes()).hexdigest() == before
    table = pd.read_csv(tmp_path / "reports" / "sensitivity.csv")
    kinds = table.groupby("kind")["label"].nunique().to_dict()
    assert kinds == {"baseline": 1, "window": 3, "drop": len(TERMS)}
    assert set(table["version"]) == set(VERSIONS)
    frozen = table[table["label"] == "window 12 (frozen)"]
    assert (frozen["spearman_change"].dropna() == 0).all()
    summary = (tmp_path / "reports" / "sensitivity.md").read_text(encoding="utf-8")
    rows = [line for line in summary.splitlines() if line.startswith("| ")]
    variant_rows = [line for line in rows if not line.startswith("| variant")]
    # One table per version, each with a row per variant shown.
    assert len(variant_rows) == len(VERSIONS) * (1 + 3 + 5)
    assert f"{SCOPE_LABEL}: not shown, because `processed/stance_scores_document.csv`" in summary
    assert "file unchanged" in capsys.readouterr().out


def test_script_builds_only_the_variants_config_lists(tmp_path, monkeypatch):
    config = make_project(tmp_path, variants=["drop_one"])
    assert run(monkeypatch, config) == 0
    table = pd.read_csv(tmp_path / "reports" / "sensitivity.csv")
    assert set(table["kind"]) == {"baseline", "drop"}


def test_the_h2_variant_is_known_but_not_built_here(tmp_path, monkeypatch):
    names = ["window", "drop_one", "uncertainty_excluding_risk"]
    assert build_variants(LEXICON, names, [8]) == build_variants(LEXICON, names[:2], [8])
    config = make_project(tmp_path, variants=names)
    assert run(monkeypatch, config) == 0
    table = pd.read_csv(tmp_path / "reports" / "sensitivity.csv")
    assert set(table["kind"]) == {"baseline", "window", "drop"}
    summary = (tmp_path / "reports" / "sensitivity.md").read_text(encoding="utf-8")
    assert "Built here: window, drop_one; an H2 variant runs next to the H2" in summary


def test_script_refuses_an_unknown_variant(tmp_path, monkeypatch, capsys):
    config = make_project(tmp_path, variants=["window", "add_back"])
    assert run(monkeypatch, config) == 1
    assert "unknown variants: add_back" in capsys.readouterr().err
    assert not (tmp_path / "reports").exists()


def write_document_scores(root: Path, extra_hit: bool = False) -> None:
    """The document-scope scores 09 would save; every segment here is in the body too."""
    lexicon = load_lexicon(root / "lexicon.yaml", SETTINGS)
    rows = [
        {"doc_id": doc_id, "split": "lexicon_test", "scoring_scope": "document",
         **document_scores(segs, lexicon)}
        for doc_id, segs in segments().items()
    ]  # fmt: skip
    frame = pd.DataFrame(rows)
    if extra_hit:
        frame.loc[0, "hawkish_hits"] += 1
    frame.to_csv(root / "processed" / "stance_scores_document.csv", index=False)


def test_script_shows_the_document_scope_beside_the_body(tmp_path, monkeypatch):
    config = make_project(tmp_path)
    write_document_scores(tmp_path)
    assert run(monkeypatch, config) == 0
    table = pd.read_csv(tmp_path / "reports" / "sensitivity.csv")
    scope = table[table["kind"] == "scope"]
    assert set(scope["label"]) == {SCOPE_LABEL}
    assert len(scope) == len(table[table["kind"] == "baseline"])
    # The same segments in both scopes, so the document scope changes no correlation.
    assert (scope["spearman_change"].dropna() == 0).all()
    summary = (tmp_path / "reports" / "sensitivity.md").read_text(encoding="utf-8")
    rows = [line for line in summary.splitlines() if line.startswith(f"| {SCOPE_LABEL} |")]
    assert len(rows) == len(VERSIONS)
    assert "rescoring reproduces them" in summary


def test_script_refuses_document_scores_it_cannot_reproduce(tmp_path, monkeypatch, capsys):
    config = make_project(tmp_path)
    write_document_scores(tmp_path, extra_hit=True)
    assert run(monkeypatch, config, refusing_registry(monkeypatch)) == 1
    assert "rerun 09 with scoring_scope document" in capsys.readouterr().err
    assert not (tmp_path / "reports").exists()
