"""Tests for the script behaviour `make all` relies on: an existing registry is kept, and
derivation never rewrites a frozen lexicon. On temporary projects only."""

import importlib.util
import sys
from pathlib import Path

import pandas as pd
import pytest
import yaml


def load(name: str):
    path = Path(__file__).parent.parent / "scripts" / f"{name}.py"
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


LEXICON = """rules:
  - id: R1
    min_occurrences: 2
frozen: {frozen}

{block}terms: []
"""
BLOCK = """# Candidates withheld by R1: fewer occurrences than min_occurrences in the
# pooled lexicon_dev prose. Written by scripts/07_derive_lexicon.py; never deleted.
withheld_by_r1:
  - {{term: "pause", count: {count}}}

"""


def derivation_project(root: Path, frozen: bool, count: int) -> Path:
    for folder in ("config", "interim"):
        (root / folder).mkdir()
    pd.DataFrame(
        {
            "doc_id": "mp_dev",
            "seg_id": [1, 2],
            "para_id": pd.array([1, 1], dtype="Int64"),
            "text": ["The CRR was raised again this year.", "The CRR stays at its level."],
            "is_prose": True,
        }
    ).to_parquet(root / "interim" / "mp_dev.segments.parquet", index=False)
    candidates = {"terms": [{"term": "cash reserve ratio", "forms": ["CRR"]},
                            {"term": "pause", "forms": ["pause"]}]}  # fmt: skip
    (root / "candidates.yaml").write_text(yaml.safe_dump(candidates), encoding="utf-8")
    text = LEXICON.format(frozen=str(frozen).lower(), block=BLOCK.format(count=count))
    (root / "lexicon.yaml").write_text(text, encoding="utf-8")
    values = {
        "paths": {"interim": "interim"},
        "segmentation": {"segments_name": "{doc_id}.segments.parquet"},
        "splits": {"lexicon_dev": ["mp_dev"], "lexicon_test": ["mp_test"]},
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


def test_derivation_still_writes_an_unfrozen_lexicon(tmp_path, monkeypatch):
    config = derivation_project(tmp_path, frozen=False, count=5)
    assert run(monkeypatch, "07_derive_lexicon", config) == 0
    text = (tmp_path / "lexicon.yaml").read_text(encoding="utf-8")
    assert '{term: "pause", count: 0}' in text and "count: 5" not in text
