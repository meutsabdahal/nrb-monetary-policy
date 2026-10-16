"""Tests for the fixed lexicon split in config and the lexicon leakage guard."""

from pathlib import Path

import pytest

from nrbnlp.config import load_config
from nrbnlp.registry import COLUMNS, RATE_COLUMNS
from nrbnlp.splits import LeakageError, draw_split, guard_lexicon_inputs

CONFIG_PATH = Path(__file__).resolve().parents[1] / "config" / "config.yaml"


@pytest.fixture(scope="module")
def config_values() -> dict:
    return load_config(CONFIG_PATH).values


# The split recorded in config


def test_no_document_in_both_sets(config_values: dict) -> None:
    splits = config_values["splits"]
    overlap = sorted(set(splits["lexicon_dev"]) & set(splits["lexicon_test"]))
    assert not overlap, f"in both lexicon_dev and lexicon_test: {overlap}"


def test_recorded_split_matches_its_seeded_draw(config_values: dict) -> None:
    corpus, splits = config_values["corpus"], config_values["splits"]
    split = draw_split(
        corpus["first_fy"],
        corpus["last_fy"],
        splits["test_from_fy"],
        splits["holdout_draws"],
        splits["holdout_seed"],
    )
    assert splits["lexicon_dev"] == split.lexicon_dev, "lexicon_dev was edited after the draw"
    assert splits["lexicon_test"] == split.lexicon_test, "lexicon_test was edited after the draw"


# draw_split, on its own


def test_draw_is_reproducible() -> None:
    args = ("2066/67", "2082/83", "2076/77", 2, 7)
    assert draw_split(*args) == draw_split(*args)


def test_draw_partitions_the_corpus() -> None:
    split = draw_split("2066/67", "2082/83", "2076/77", 2, 7)
    later = [f"mp_{year}_{(year + 1) % 100:02d}" for year in range(2076, 2083)]
    assert len(split.drawn) == 2
    assert not set(split.drawn) & set(later)
    assert split.lexicon_test == sorted(split.drawn + later)
    assert len(split.lexicon_dev) + len(split.lexicon_test) == 17
    assert not set(split.lexicon_dev) & set(split.lexicon_test)


def test_boundary_outside_corpus_is_rejected() -> None:
    with pytest.raises(ValueError, match="test_from_fy"):
        draw_split("2066/67", "2082/83", "2066/67", 2, 7)


# guard_lexicon_inputs

SPLITS = {"lexicon_dev": ["mp_dev_a", "mp_dev_b"], "lexicon_test": ["mp_test_a"]}
SAFE_COLUMNS = [column for column in COLUMNS if column not in RATE_COLUMNS]


def test_guard_accepts_dev_documents_and_safe_columns() -> None:
    guard_lexicon_inputs(["mp_dev_a", "mp_dev_b"], SPLITS, columns=SAFE_COLUMNS)


def test_guard_rejects_test_document() -> None:
    with pytest.raises(LeakageError, match="lexicon_test documents.*mp_test_a"):
        guard_lexicon_inputs(["mp_dev_a", "mp_test_a"], SPLITS)


def test_guard_rejects_document_outside_lexicon_dev() -> None:
    with pytest.raises(LeakageError, match="not in lexicon_dev.*mp_unknown"):
        guard_lexicon_inputs(["mp_dev_a", "mp_unknown"], SPLITS)


@pytest.mark.parametrize("column", RATE_COLUMNS)
def test_guard_rejects_rate_column(column: str) -> None:
    with pytest.raises(LeakageError, match=f"rate columns.*{column}"):
        guard_lexicon_inputs(["mp_dev_a"], SPLITS, columns=["doc_id", column])


def test_guard_rejects_every_test_document_in_config(config_values: dict) -> None:
    splits = config_values["splits"]
    for doc_id in splits["lexicon_test"]:
        with pytest.raises(LeakageError):
            guard_lexicon_inputs([doc_id], splits)
