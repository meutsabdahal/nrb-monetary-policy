"""Tests for the script behaviour `make all` relies on: an existing registry is kept,
derivation never rewrites a frozen lexicon, unavailable statements are skipped and named
once, and make all leaves out the translation check. On temporary projects only."""

import importlib.util
import re
import sys
from pathlib import Path

import pandas as pd
import pytest
import yaml

from nrbnlp.registry import COLUMNS, read_registry, write_registry

ROOT = Path(__file__).parent.parent
SKIPPED = "unavailable, skipped: mp_2066_67 (no English or Nepali PDF found)"


def load(name: str):
    path = ROOT / "scripts" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name.replace(".", "_"), path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run(monkeypatch, name: str, config: Path, *extra: str) -> int:
    monkeypatch.setattr(sys, "argv", [f"{name}.py", "--config", str(config), *extra])
    return load(name).main()


def registry_project(root: Path) -> Path:
    (root / "config").mkdir()
    values = {
        "corpus": {"first_fy": "2066/67", "last_fy": "2067/68"},
        "paths": {"raw_en": "raw/en", "raw_ne": "raw/ne"},
        "registry": {"path": "registry.csv", "pdf_name": "{doc_id}.pdf"},
    }
    config = root / "config" / "config.yaml"
    config.write_text(yaml.safe_dump(values), encoding="utf-8")
    return config


def test_an_existing_registry_is_kept_only_when_asked(tmp_path, monkeypatch, capsys):
    config = registry_project(tmp_path)
    assert run(monkeypatch, "01_registry", config) == 0
    registry = tmp_path / "registry.csv"
    registry.write_text(registry.read_text(encoding="utf-8") + "# hand-entered\n", encoding="utf-8")
    kept = registry.read_text(encoding="utf-8")
    assert run(monkeypatch, "01_registry", config) == 1
    assert run(monkeypatch, "01_registry", config, "--keep-existing") == 0
    assert "kept unchanged" in capsys.readouterr().out
    assert registry.read_text(encoding="utf-8") == kept


def mark_unavailable(registry: Path, doc_id: str, reason: str) -> None:
    _, rows = read_registry(registry)
    for row in rows:
        if row["doc_id"] == doc_id:
            row.update(pdf_status="unavailable", pdf_status_reason=reason)
    write_registry(rows, registry, overwrite=True)


def test_validator_accepts_an_unavailable_statement_and_names_it(tmp_path, monkeypatch, capsys):
    config = registry_project(tmp_path)
    run(monkeypatch, "01_registry", config)
    registry = tmp_path / "registry.csv"
    mark_unavailable(registry, "mp_2066_67", "no English or Nepali PDF found")
    _, rows = read_registry(registry)
    for row in rows:
        if row["doc_id"] == "mp_2067_68":
            row.update(release_date="2010-07-01", governor="Example", policy_rate="6.5",
                       rate_type="bank_rate", rate_change_bp="0", rate_direction="hold",
                       rate_status="fixed", rate_source="synthetic", en_pages="10")  # fmt: skip
            for column in ("en_pdf", "ne_pdf"):
                (tmp_path / row[column]).parent.mkdir(parents=True, exist_ok=True)
                (tmp_path / row[column]).touch()
    write_registry(rows, registry, overwrite=True)
    values = yaml.safe_load(config.read_text(encoding="utf-8"))
    optional = ("notes", "pdf_status_reason", "rate_status_reason")
    values["registry"]["required"] = [c for c in COLUMNS if c not in optional]
    config.write_text(yaml.safe_dump(values), encoding="utf-8")
    capsys.readouterr()
    assert run(monkeypatch, "01b_validate_registry", config) == 0
    out = capsys.readouterr().out
    assert out.count(SKIPPED) == 1 and "OK" in out


def test_extraction_skips_an_unavailable_statement_once(tmp_path, monkeypatch, capsys):
    config = registry_project(tmp_path)
    run(monkeypatch, "01_registry", config)
    mark_unavailable(tmp_path / "registry.csv", "mp_2066_67", "no English or Nepali PDF found")
    values = yaml.safe_load(config.read_text(encoding="utf-8"))
    values["paths"]["interim"] = "interim"
    values["extraction"] = {"min_upright_share": 0.5, "text_name": "{doc_id}.en.txt",
                            "report_name": "{doc_id}.en.extraction.json"}  # fmt: skip
    config.write_text(yaml.safe_dump(values), encoding="utf-8")
    capsys.readouterr()
    assert run(monkeypatch, "02_extract", config) == 0
    out = capsys.readouterr().out
    # Named once as unavailable; only the other statement is a missing PDF.
    assert out.count("mp_2066_67") == 1 and out.count(SKIPPED) == 1
    assert "skipped, no PDF on disk: mp_2067_68" in out


def make_targets() -> dict[str, list[str]]:
    """The scripts each Makefile target runs, in order."""
    targets: dict[str, list[str]] = {}
    current = None
    for line in (ROOT / "Makefile").read_text(encoding="utf-8").splitlines():
        if match := re.match(r"^([\w-]+):", line):
            current = targets.setdefault(match[1], [])
        elif line.startswith("\t") and current is not None:
            current += re.findall(r"scripts/(\S+\.py)", line)
    return targets


def test_make_all_runs_every_script_except_the_two_checks():
    targets = make_targets()
    scripts = sorted(path.name for path in (ROOT / "scripts").glob("*.py"))
    alone = {
        "13_mt_check.py",
        "06b_lm_may_check.py",
        "07c_r6_purity.py",
        "09b_stance_oos_summary.py",
    }
    assert targets["all"] == [name for name in scripts if name not in alone]
    assert targets["mt-check"] == ["13_mt_check.py"]
    assert targets["may-check"] == ["06b_lm_may_check.py"]
    assert targets["r6-purity"] == ["07c_r6_purity.py"]
    assert targets["oos-summary"] == ["09b_stance_oos_summary.py"]
    # The document scope: the scoring and analysis scripts again, before 14 in make all.
    assert targets["document-scope"] == [
        "06_score_lm.py", "08_score_finbert.py", "09_stance_oos.py", "10_h1.py", "11_h2.py",
    ]  # fmt: skip
    all_lines = (ROOT / "Makefile").read_text(encoding="utf-8").split("\nall:\n")[1]
    assert all_lines.index("$(MAKE) document-scope") < all_lines.index("14_sensitivity.py")


def test_the_document_scope_config_differs_from_the_config_in_its_scope_only(tmp_path):
    import subprocess

    makefile = (ROOT / "Makefile").read_text(encoding="utf-8")
    command = next(line.strip() for line in makefile.splitlines() if line.startswith("\tsed "))
    command = command.replace("$$", "$").replace("$(DOCUMENT_CONFIG)", str(tmp_path / "d.yaml"))
    subprocess.run(command, shell=True, check=True, cwd=ROOT)
    body = yaml.safe_load((ROOT / "config" / "config.yaml").read_text(encoding="utf-8"))
    document = yaml.safe_load((tmp_path / "d.yaml").read_text(encoding="utf-8"))
    assert body["scoring_scope"] == "body" and document["scoring_scope"] == "document"
    assert {k: v for k, v in document.items() if k != "scoring_scope"} == {
        k: v for k, v in body.items() if k != "scoring_scope"
    }


LEXICON = """rules:
  - id: R1
    min_occurrences: 2
frozen: {frozen}

{block}terms: {terms}
"""
BLOCK = """# Candidates withheld by R1: fewer occurrences than min_occurrences in the
# pooled lexicon_dev prose. Written by scripts/07_derive_lexicon.py; never deleted.
withheld_by_r1:
  - {{term: "pause", count: {count}}}

"""


def derivation_project(
    root: Path, frozen: bool, count: int, scope: str = "body", terms: str = "[]"
) -> Path:
    for folder in ("config", "interim"):
        (root / folder).mkdir()
    rows = []
    for doc_id in ("mp_old", "mp_dev", "mp_late", "mp_test"):
        row = dict.fromkeys(COLUMNS, "")
        row.update(doc_id=doc_id, pdf_status="available")
        if doc_id == "mp_old":
            row.update(pdf_status="unavailable", pdf_status_reason="no PDF")
        rows.append(row)
    write_registry(rows, root / "registry.csv")
    # Segment 1 is front matter, outside the body: only the document scope counts it.
    # mp_late is lexicon_dev but outside the pinned derivation set: never read.
    for doc_id in ("mp_dev", "mp_late"):
        pd.DataFrame(
            {
                "doc_id": doc_id,
                "seg_id": [1, 2, 3],
                "para_id": pd.array([None, 1, 1], dtype="Int64"),
                "text": ["The CRR in the front matter of the year.",
                         "The CRR was raised again this year.", "The CRR stays at its level."],
                "is_prose": True,
                "section_id": pd.array([None, 1, 1], dtype="Int64"),
                "section": pd.array([None, "Review", "Review"], dtype="string"),
            }
        ).to_parquet(root / "interim" / f"{doc_id}.segments.parquet", index=False)  # fmt: skip
    candidates = {"terms": [{"term": "cash reserve ratio", "forms": ["CRR"]},
                            {"term": "pause", "forms": ["pause"]}]}  # fmt: skip
    (root / "candidates.yaml").write_text(yaml.safe_dump(candidates), encoding="utf-8")
    text = LEXICON.format(frozen=str(frozen).lower(), block=BLOCK.format(count=count), terms=terms)
    (root / "lexicon.yaml").write_text(text, encoding="utf-8")
    values = {
        "scoring_scope": scope,
        "paths": {"interim": "interim"},
        "segmentation": {"segments_name": "{doc_id}.segments.parquet"},
        "registry": {"path": "registry.csv"},
        "splits": {
            "lexicon_dev": ["mp_old", "mp_dev", "mp_late"],
            "lexicon_test": ["mp_test"],
            "lexicon_derivation_docs": ["mp_old", "mp_dev"],
        },
        "stance": {
            "lexicon": "lexicon.yaml",
            "candidates": "candidates.yaml",
            "r1_report": "r1.csv",
        },  # fmt: skip
    }
    config = root / "config" / "config.yaml"
    config.write_text(yaml.safe_dump(values), encoding="utf-8")
    return config


@pytest.mark.parametrize("count, code", [(0, 0), (5, 1)])
def test_derivation_never_rewrites_a_frozen_lexicon(tmp_path, monkeypatch, capsys, count, code):
    # "pause" occurs 0 times: a frozen block saying 0 is reproduced, one saying 5 is not.
    config = derivation_project(tmp_path, frozen=True, count=count)
    before = (tmp_path / "lexicon.yaml").read_bytes()
    assert run(monkeypatch, "07_derive_lexicon", config) == code
    assert (tmp_path / "lexicon.yaml").read_bytes() == before
    out, err = capsys.readouterr()
    assert ("reproduces its withheld_by_r1 block" in out) == (code == 0)
    assert ("not written" in err) == (code == 1)


def test_r1_counts_the_body_and_only_the_primary_scope_writes_the_lexicon(
    tmp_path, monkeypatch, capsys
):
    config = derivation_project(tmp_path, frozen=False, count=5)
    assert run(monkeypatch, "07_derive_lexicon", config) == 0
    body = pd.read_csv(tmp_path / "r1.csv").set_index("term")
    # Not the front matter's, and not mp_late's, outside the derivation set.
    assert body.at["cash reserve ratio", "occurrences"] == 2
    assert body.at["cash reserve ratio", "documents"] == 1
    assert "lexicon_dev documents read: 1 (mp_dev)" in capsys.readouterr().out
    written = (tmp_path / "lexicon.yaml").read_bytes()
    assert b"count: 0" in written
    (tmp_path / "doc").mkdir()
    config = derivation_project(tmp_path / "doc", frozen=False, count=5, scope="document")
    before = (tmp_path / "doc" / "lexicon.yaml").read_bytes()
    assert run(monkeypatch, "07_derive_lexicon", config) == 0
    document = pd.read_csv(tmp_path / "doc" / "r1_document.csv").set_index("term")
    assert document.at["cash reserve ratio", "occurrences"] == 3
    assert (tmp_path / "doc" / "lexicon.yaml").read_bytes() == before
    assert "document is not primary" in capsys.readouterr().out


ENTRY = '[{term: "cash reserve ratio", forms: ["CRR"], role: two_way, polarity: direct}]'
WITHHELD_ENTRY = '[{term: "pause", forms: ["pause"], role: direction, polarity: down}]'


def test_r1_never_changes_an_entry(tmp_path, monkeypatch):
    config = derivation_project(tmp_path, frozen=False, count=5, terms=ENTRY)
    assert run(monkeypatch, "07_derive_lexicon", config) == 0
    text = (tmp_path / "lexicon.yaml").read_text(encoding="utf-8")
    assert text.endswith(f"terms: {ENTRY}\n") and '{term: "pause", count: 0}' in text


def test_r1_refuses_to_withhold_a_term_with_an_entry(tmp_path, monkeypatch, capsys):
    # "pause" occurs 0 times, but has an entry: the user decides, nothing is written.
    config = derivation_project(tmp_path, frozen=False, count=5, terms=WITHHELD_ENTRY)
    before = (tmp_path / "lexicon.yaml").read_bytes()
    assert run(monkeypatch, "07_derive_lexicon", config) == 1
    assert "withholds terms that have entries" in capsys.readouterr().err
    assert (tmp_path / "lexicon.yaml").read_bytes() == before


def test_derivation_still_writes_an_unfrozen_lexicon(tmp_path, monkeypatch, capsys):
    config = derivation_project(tmp_path, frozen=False, count=5)
    assert run(monkeypatch, "07_derive_lexicon", config) == 0
    out = capsys.readouterr().out
    # mp_old is unavailable: named once, and not reported as a document with no segments.
    assert out.count("unavailable, skipped: mp_old (no PDF)") == 1
    assert "no segments" not in out
    text = (tmp_path / "lexicon.yaml").read_text(encoding="utf-8")
    assert '{term: "pause", count: 0}' in text and "count: 5" not in text


def audit_project(root: Path) -> Path:
    """A lexicon_dev statement with body and front-matter segments, a held-out one."""
    from test_stance import SETTINGS, TERMS

    for folder in ("config", "interim"):
        (root / folder).mkdir()
    rows = []
    for doc_id in ("mp_dev", "mp_late", "mp_test"):
        row = dict.fromkeys(COLUMNS, "")
        row.update(doc_id=doc_id, pdf_status="available")
        rows.append(row)
    write_registry(rows, root / "registry.csv")
    texts = [
        (None, "The CRR was raised in the front matter of the year."),
        (1, "The CRR was raised by one percentage point this year."),
        (1, "The SLR was kept unchanged though other rates were raised."),
        (1, "Repo auctions injected liquidity, but the bank rate stayed."),
        # Names another central bank, so not scored (S13).
        (1, "The Reserve Bank of India raised the CRR this year."),
    ]
    # mp_late is lexicon_dev but outside the pinned derivation set: never read.
    for doc_id in ("mp_dev", "mp_late", "mp_test"):
        pd.DataFrame(
            {
                "doc_id": doc_id,
                "seg_id": range(1, len(texts) + 1),
                "para_id": pd.array([p for p, _ in texts], dtype="Int64"),
                "text": [t for _, t in texts],
                "is_prose": True,
                "section_id": pd.array([p for p, _ in texts], dtype="Int64"),
                "section": pd.array(["Review" if p else None for p, _ in texts], dtype="string"),
            }
        ).to_parquet(root / "interim" / f"{doc_id}.segments.parquet", index=False)
    rules = [{"id": "R4", "window_tokens": 12}, {"id": "R6", "min_purity": 0.9}]
    values = {"rules": rules, "frozen": False, "terms": TERMS}
    (root / "lexicon.yaml").write_text(yaml.safe_dump(values), encoding="utf-8")
    config = {
        "scoring_scope": "body",
        "paths": {"interim": "interim"},
        "segmentation": {"segments_name": "{doc_id}.segments.parquet"},
        "registry": {"path": "registry.csv"},
        "splits": {
            "lexicon_dev": ["mp_dev", "mp_late"],
            "lexicon_test": ["mp_test"],
            "lexicon_derivation_docs": ["mp_dev"],
        },
        "stance": {
            "lexicon": "lexicon.yaml",
            **SETTINGS,
            "r6": {
                "worksheet": "r6.csv",
                "summary": "r6_summary.csv",
                "sample_size": 40,
                "seed": 3,
                "purity": "r6_purity.csv",
            },
        },  # fmt: skip
    }
    path = root / "config" / "config.yaml"
    path.write_text(yaml.safe_dump(config), encoding="utf-8")
    return path


def test_audit_writes_the_r6_worksheet_and_summary_on_the_body(tmp_path, monkeypatch, capsys):
    from nrbnlp.lexicon_derivation import WORKSHEET_COLUMNS

    config = audit_project(tmp_path)
    assert run(monkeypatch, "07b_audit", config) == 0
    worksheet = pd.read_csv(tmp_path / "r6.csv", keep_default_na=False)
    assert list(worksheet.columns) == list(WORKSHEET_COLUMNS)
    # Body only, never the lexicon_test statement, and only the derivation set: neither
    # the front matter's CRR nor mp_late's is read.
    assert set(worksheet["doc_id"]) == {"mp_dev"}
    found = zip(worksheet["seg_id"], worksheet["term"], worksheet["row_type"], strict=True)
    assert sorted(found) == [
        (2, "cash reserve ratio", "hit"),
        (3, "statutory liquidity requirement", "held"),
        (4, "repo", "hit"),
    ]
    assert set(worksheet["monetary"]) == {""} and set(worksheet["hold_correct"]) == {""}
    summary = pd.read_csv(tmp_path / "r6_summary.csv").set_index("term")
    assert summary.at["policy rate", "unscored"] == 0
    assert summary.at["cash reserve ratio", "occurrences"] == 1
    assert bool(summary.at["tightening", "never_fires"])
    # Counts per term only: no per-document score or total.
    assert list(summary.reset_index().columns) == [
        "term", "role", "polarity", "occurrences", "documents", "hits", "rows", "sample_size",
        "ties", "held", "negation_voided", "in_blocked", "unscored", "paired_hits", "unpaired",
        "never_fires",
    ]  # fmt: skip
    out = capsys.readouterr().out
    assert "held, by hold word: kept 1" in out and "never fire:" in out
    assert "segments naming another central bank, not scored (S13): 1" in out


def judge(path: Path, monetary: str = "y", hold_correct: str = "y") -> pd.DataFrame:
    worksheet = pd.read_csv(path, dtype=str, keep_default_na=False)
    worksheet["monetary"] = monetary
    worksheet.loc[worksheet["row_type"] == "held", "hold_correct"] = hold_correct
    worksheet.to_csv(path, index=False)
    return worksheet


def drop_repo(root: Path) -> None:
    values = yaml.safe_load((root / "lexicon.yaml").read_text(encoding="utf-8"))
    values["terms"] = [t for t in values["terms"] if t["term"] != "repo"]
    (root / "lexicon.yaml").write_text(yaml.safe_dump(values), encoding="utf-8")


def test_audit_never_replaces_judgements(tmp_path, monkeypatch, capsys):
    config = audit_project(tmp_path)
    assert run(monkeypatch, "07b_audit", config) == 0
    judge(tmp_path / "r6.csv", monetary="n")
    before = (tmp_path / "r6.csv").read_bytes()
    # The same rows: the judged worksheet is kept as it is.
    assert run(monkeypatch, "07b_audit", config) == 0
    assert (tmp_path / "r6.csv").read_bytes() == before
    assert "kept as it is" in capsys.readouterr().out
    # Fewer rows: the judgements stay on the rows that still exist (K6).
    drop_repo(tmp_path)
    assert run(monkeypatch, "07b_audit", config) == 0
    worksheet = pd.read_csv(tmp_path / "r6.csv", dtype=str, keep_default_na=False)
    assert worksheet["term"].tolist() == ["cash reserve ratio", "statutory liquidity requirement"]
    assert worksheet["monetary"].tolist() == ["n", "n"]
    assert worksheet["hold_correct"].tolist() == ["", "y"]
    out = capsys.readouterr().out
    assert "judgements kept on 2 rows that still exist; 1 rows no longer exist; 0 new" in out


def test_audit_leaves_new_rows_blank_and_lists_them(tmp_path, monkeypatch, capsys):
    config = audit_project(tmp_path)
    assert run(monkeypatch, "07b_audit", config) == 0
    judge(tmp_path / "r6.csv", monetary="n")
    # Blocking "kept unchanged" for both its hold words frees the SLR to pair with
    # "raised": the held row goes, and a hit row takes its place, for the user to judge.
    values = yaml.safe_load(config.read_text(encoding="utf-8"))
    values["stance"]["hold_word_blocked"] = {w: ["kept unchanged"] for w in ("kept", "unchanged")}
    config.write_text(yaml.safe_dump(values), encoding="utf-8")
    assert run(monkeypatch, "07b_audit", config) == 0
    worksheet = pd.read_csv(tmp_path / "r6.csv", dtype=str, keep_default_na=False)
    found = zip(worksheet["term"], worksheet["row_type"], worksheet["monetary"], strict=True)
    assert list(found) == [
        ("cash reserve ratio", "hit", "n"),
        ("statutory liquidity requirement", "hit", ""),
        ("repo", "hit", "n"),
    ]
    out = capsys.readouterr().out
    assert "1 rows no longer exist; 1 new rows left blank for the user" in out
    assert "new row 2: statutory liquidity requirement (two_way, hit), span 'SLR'" in out
    # 07c reports the SLR and "up" as pending until the user judges the new row.
    assert run(monkeypatch, "07c_r6_purity", config) == 0
    purity = pd.read_csv(tmp_path / "r6_purity.csv").set_index(["kind", "name"])
    slr = purity.loc[("term", "statutory liquidity requirement")]
    assert (slr["n"], slr["pending"], slr["status"]) == (0, 1, "pending")
    assert purity.loc[("term", "repo"), ["n", "pending", "status"]].tolist() == [1, 0, "below"]


def test_purity_from_the_judged_worksheet(tmp_path, monkeypatch, capsys):
    config = audit_project(tmp_path)
    assert run(monkeypatch, "07b_audit", config) == 0
    # Unjudged: every item with rows is pending.
    assert run(monkeypatch, "07c_r6_purity", config) == 0
    pending = pd.read_csv(tmp_path / "r6_purity.csv").set_index(["kind", "name"])
    assert pending.loc[("term", "cash reserve ratio"), ["n", "pending", "status"]].tolist() == [
        0, 1, "pending"]  # fmt: skip
    assert "pending, with rows not yet judged: cash reserve ratio" in capsys.readouterr().out
    judge(tmp_path / "r6.csv")
    assert run(monkeypatch, "07c_r6_purity", config) == 0
    purity = pd.read_csv(tmp_path / "r6_purity.csv").set_index(["kind", "name"])
    assert purity.loc[("term", "cash reserve ratio"), ["n", "purity", "status"]].tolist() == [
        1, 1.0, "pass"]  # fmt: skip
    assert purity.loc[("direction_word", "up"), "n"] == 1
    assert purity.loc[("hold_word", "kept"), ["n", "status"]].tolist() == [1, "pass"]
    assert purity.loc[("term", "tightening"), "status"] == "no rows"
    assert "below min_purity: none" in capsys.readouterr().out


def test_purity_refuses_a_worksheet_the_lexicon_no_longer_gives(tmp_path, monkeypatch, capsys):
    config = audit_project(tmp_path)
    assert run(monkeypatch, "07b_audit", config) == 0
    judge(tmp_path / "r6.csv")
    drop_repo(tmp_path)
    assert run(monkeypatch, "07c_r6_purity", config) == 1
    assert "no longer matches the audit" in capsys.readouterr().err
    assert not (tmp_path / "r6_purity.csv").exists()


def test_purity_compares_with_r6s_threshold_as_a_share(tmp_path, monkeypatch, capsys):
    # R6's min_purity is 0.9, not an integer: a purity of 0 is below it.
    config = audit_project(tmp_path)
    assert run(monkeypatch, "07b_audit", config) == 0
    worksheet = judge(tmp_path / "r6.csv")
    worksheet.loc[worksheet["term"] == "cash reserve ratio", "monetary"] = "n"
    worksheet.to_csv(tmp_path / "r6.csv", index=False)
    assert run(monkeypatch, "07c_r6_purity", config) == 0
    out = capsys.readouterr().out
    assert "R6 min_purity 0.9;" in out
    purity = pd.read_csv(tmp_path / "r6_purity.csv").set_index(["kind", "name"])
    crr = purity.loc[("term", "cash reserve ratio")]
    assert (crr["purity"], crr["min_purity"], crr["status"]) == (0.0, 0.9, "below")
    assert purity.loc[("direction_word", "up"), "status"] == "below"
    assert "below min_purity: cash reserve ratio, up" in out
