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
from nrbnlp.stance import VERSIONS, document_scores, lexicon_from_values, load_lexicon
from test_stance import SETTINGS, TERMS

VALUES = {
    "rules": [{"id": "R4", "window_tokens": 12}],
    "frozen": True,
    "withheld_by_r1": [
        {"term": "loosening", "count": 0, "role": "one_way", "polarity": "dovish"},
        {"term": "downward", "count": 1, "role": "direction", "polarity": "down"},
    ],
    "terms": TERMS,
}
CANDIDATES = {"loosening": ["loosening"], "downward": ["downward"]}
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


def test_withheld_terms_are_added_back_with_their_recorded_roles():
    variant = add_back_variant(VALUES, SETTINGS, "frozen123456", CANDIDATES)
    assert variant.kind == "add_back" and variant.lexicon.digest == "frozen123456+withheld"
    terms = {e.term: e for e in variant.lexicon.entries}
    assert terms["loosening"].role == "one_way" and terms["downward"].role == "direction"
    segments = {"d": [("Monetary loosening continued this year.", True)]}
    assert score_documents(segments, variant.lexicon).at[0, "dovish_hits"] == 1
    assert "withheld_by_r1" in VALUES and len(VALUES["terms"]) == len(TERMS)  # untouched


def test_add_back_reports_why_it_cannot_be_built():
    no_roles = {**VALUES, "withheld_by_r1": [{"term": "loosening", "count": 0}]}
    assert "have no role and polarity" in add_back_variant(no_roles, SETTINGS, "x", CANDIDATES)
    assert "withholds no term" in add_back_variant(
        {**VALUES, "withheld_by_r1": []}, SETTINGS, "x", {}
    )
    assert "not in candidates.yaml" in add_back_variant(
        VALUES, SETTINGS, "x", {"loosening": ["loosening"]}
    )
    clash = {**VALUES, "withheld_by_r1": [{"term": "cut", "count": 1, "role": "direction",
                                           "polarity": "down"}]}  # fmt: skip
    assert "breaks a rule" in add_back_variant(clash, SETTINGS, "x", {"cut": ["cut"]})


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
    text = summary_markdown(
        table, [b.label, "window 8"], {"withheld_by_r1 added back": "no roles"}, []
    )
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
            "| withheld_by_r1 added back",
        ]
        assert "(+" in rows[2] or "(-" in rows[2]
    assert "not built: no roles" in rows[3]


# The script, end to end, on a temporary project.


def load_script():
    path = Path(__file__).parent.parent / "scripts" / "14_sensitivity.py"
    spec = importlib.util.spec_from_file_location("sensitivity_script", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def make_project(root: Path, frozen: bool = True, allow: bool = True, **blank) -> Path:
    for folder in ("config", "interim", "processed"):
        (root / folder).mkdir()
    values = copy.deepcopy(VALUES)
    values["frozen"] = frozen
    (root / "lexicon.yaml").write_text(yaml.safe_dump(values, allow_unicode=True), encoding="utf-8")
    candidates = {"terms": [{"term": t, "forms": f} for t, f in CANDIDATES.items()]}
    (root / "candidates.yaml").write_text(yaml.safe_dump(candidates), encoding="utf-8")
    lexicon = load_lexicon(root / "lexicon.yaml", SETTINGS)
    rows = []
    for doc_id, segs in segments().items():
        pd.DataFrame({"doc_id": doc_id, "seg_id": range(1, len(segs) + 1),
                      "text": [t for t, _ in segs], "is_prose": True}).to_parquet(
            root / "interim" / f"{doc_id}.segments.parquet", index=False)  # fmt: skip
        rows.append({"doc_id": doc_id, "split": "lexicon_test", **document_scores(segs, lexicon)})
    pd.DataFrame(rows).to_csv(root / "processed" / "stance_scores.csv", index=False)
    write_registry(registry_rows(**blank), root / "registry.csv")
    config_values = {
        "paths": {"interim": "interim"},
        "segmentation": {"segments_name": "{doc_id}.segments.parquet"},
        "registry": {"path": "registry.csv"},
        "stance": {
            "lexicon": "lexicon.yaml",
            "candidates": "candidates.yaml",
            "scores": "processed/stance_scores.csv",
            **SETTINGS,
        },  # fmt: skip
        "sensitivity": {
            "windows": [8, 12, 16],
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
    assert kinds == {"baseline": 1, "window": 3, "drop": len(TERMS), "add_back": 1}
    assert set(table["version"]) == set(VERSIONS)
    frozen = table[table["label"] == "window 12 (frozen)"]
    assert (frozen["spearman_change"].dropna() == 0).all()
    summary = (tmp_path / "reports" / "sensitivity.md").read_text(encoding="utf-8")
    rows = [line for line in summary.splitlines() if line.startswith("| ")]
    variant_rows = [line for line in rows if not line.startswith("| variant")]
    # One table per version, each with a row per variant shown.
    assert len(variant_rows) == len(VERSIONS) * (1 + 3 + 5 + 1)
    assert "file unchanged" in capsys.readouterr().out


@pytest.mark.parametrize("withheld", [[{"term": "loosening", "count": 0}]])
def test_script_says_why_the_add_back_variant_was_not_built(
    tmp_path, monkeypatch, capsys, withheld
):
    config = make_project(tmp_path)
    path = tmp_path / "lexicon.yaml"
    values = yaml.safe_load(path.read_text(encoding="utf-8"))
    values["withheld_by_r1"] = withheld
    path.write_text(yaml.safe_dump(values, allow_unicode=True), encoding="utf-8")
    # The scores must come from this lexicon file, so rewrite their digest.
    scores = pd.read_csv(tmp_path / "processed" / "stance_scores.csv")
    scores["lexicon_sha256"] = load_lexicon(path, SETTINGS).digest
    scores.to_csv(tmp_path / "processed" / "stance_scores.csv", index=False)
    assert run(monkeypatch, config) == 0
    assert "not built: 1 withheld terms have no role" in capsys.readouterr().out
    summary = (tmp_path / "reports" / "sensitivity.md").read_text(encoding="utf-8")
    assert "| withheld_by_r1 added back | not built:" in summary
