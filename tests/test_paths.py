"""Path-resolution tests.

The pipeline is a chain of stages that pass files to each other, so a silent
path failure looks exactly like "no documents to process". These cover the
resolution rules that keep that from happening.
"""
import pandas as pd
import pytest

from nrbnlp.config import Config, load_config, project_root
from nrbnlp.registry import build_registry, find_pdf, load_registry, save_registry


def test_project_root_holds_the_config():
    assert (project_root() / "config" / "config.yaml").is_file()


def test_config_paths_are_absolute_and_rooted():
    cfg = load_config()
    for key in ("raw_en", "raw_ne", "interim", "processed", "reports"):
        p = cfg.path(key)
        assert p.is_absolute()
        assert p.is_relative_to(cfg.root)


def test_relativize_round_trips(tmp_path):
    cfg = Config({"paths": {}}, tmp_path)
    assert cfg.relativize(tmp_path / "data" / "x.pdf") == "data/x.pdf"
    assert cfg.resolve("data/x.pdf") == tmp_path / "data" / "x.pdf"


def test_relativize_leaves_outside_paths_absolute(tmp_path):
    cfg = Config({"paths": {}}, tmp_path)
    outside = tmp_path.parent / "elsewhere.pdf"
    assert cfg.relativize(outside) == str(outside)


def test_find_pdf_prefers_the_doc_id_convention(tmp_path):
    (tmp_path / "mp_2076_77.pdf").write_bytes(b"%PDF-")
    (tmp_path / "Monetary Policy for 19-20 (76-77).pdf").write_bytes(b"%PDF-")
    assert find_pdf(tmp_path, "mp_2076_77", "2076/77", "2019/20").name == "mp_2076_77.pdf"


def test_find_pdf_matches_nrb_download_names(tmp_path):
    (tmp_path / "Monetary Policy for 19-20 (76-77).pdf").write_bytes(b"%PDF-")
    (tmp_path / "Monetary Policy for 20-21 (77-78).pdf").write_bytes(b"%PDF-")
    found = find_pdf(tmp_path, "mp_2077_78", "2077/78", "2020/21")
    assert found is not None and "77-78" in found.name


def test_find_pdf_returns_none_when_absent(tmp_path):
    (tmp_path / "Monetary Policy for 19-20 (76-77).pdf").write_bytes(b"%PDF-")
    assert find_pdf(tmp_path, "mp_2082_83", "2082/83", "2025/26") is None
    assert find_pdf(tmp_path / "missing", "mp_2076_77", "2076/77") is None


def test_find_pdf_rejects_ambiguous_matches(tmp_path):
    (tmp_path / "Monetary Policy 76-77.pdf").write_bytes(b"%PDF-")
    (tmp_path / "MP 76-77 revised.pdf").write_bytes(b"%PDF-")
    with pytest.raises(ValueError, match="Ambiguous"):
        find_pdf(tmp_path, "mp_2076_77", "2076/77")


def _fixture_cfg(tmp_path) -> Config:
    for side in ("en", "ne"):
        (tmp_path / "data" / "raw" / side).mkdir(parents=True)
        (tmp_path / "data" / "raw" / side / "Monetary Policy for 19-20 (76-77).pdf").write_bytes(b"%PDF-")
    return Config(
        {
            "paths": {
                "raw_en": "data/raw/en",
                "raw_ne": "data/raw/ne",
                "registry_csv": "data/registry/corpus_registry.csv",
            },
            "validation_documents": [
                {"doc_id": "mp_2076_77", "fiscal_year_bs": "2076/77", "gregorian": "2019/20"}
            ],
        },
        tmp_path,
    )


def test_registry_stores_relative_paths(tmp_path):
    cfg = _fixture_cfg(tmp_path)
    df = build_registry(cfg)
    assert df.loc[0, "en_available"] and df.loc[0, "ne_available"]
    # Portability: nothing machine-specific may reach the CSV.
    assert not df.loc[0, "pdf_path_en"].startswith("/")
    assert df.loc[0, "pdf_path_en"] == "data/raw/en/Monetary Policy for 19-20 (76-77).pdf"


def test_load_registry_reanchors_paths(tmp_path):
    cfg = _fixture_cfg(tmp_path)
    save_registry(build_registry(cfg), cfg)
    loaded = load_registry(cfg)
    assert loaded.loc[0, "pdf_path_en"].startswith(str(tmp_path))
    assert loaded.loc[0, "en_available"] == "True"


def test_load_registry_recovers_from_a_foreign_absolute_path(tmp_path):
    """A registry written on another machine must not silently skip every doc."""
    cfg = _fixture_cfg(tmp_path)
    df = build_registry(cfg)
    df.loc[0, "pdf_path_en"] = "/home/someone-else/nrb/data/raw/en/mp_2076_77.pdf"
    df.loc[0, "en_available"] = False
    save_registry(df, cfg)

    loaded = load_registry(cfg)
    assert loaded.loc[0, "en_available"] == "True"
    assert loaded.loc[0, "pdf_path_en"].startswith(str(tmp_path))


def test_load_registry_reports_a_missing_file(tmp_path):
    cfg = _fixture_cfg(tmp_path)
    with pytest.raises(FileNotFoundError, match="01_build_registry"):
        load_registry(cfg)


def test_missing_pdf_yields_blank_path_not_a_guess(tmp_path):
    cfg = _fixture_cfg(tmp_path)
    cfg.as_dict()["validation_documents"].append(
        {"doc_id": "mp_2082_83", "fiscal_year_bs": "2082/83", "gregorian": "2025/26"}
    )
    df = build_registry(cfg)
    row = df[df.doc_id == "mp_2082_83"].iloc[0]
    assert row["pdf_path_en"] == "" and not row["en_available"]
