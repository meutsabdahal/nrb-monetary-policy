"""Tests for stance against the policy rate: fits, designs, rate groups and the script's
refusals, on synthetic documents and rates only."""

import importlib.util
import math
import sys
from pathlib import Path

import pandas as pd
import pytest
import yaml

from nrbnlp.registry import COLUMNS, write_registry
from nrbnlp.stance import VERSIONS
from nrbnlp.stance_oos import (
    MEASURES,
    MIN_DOCUMENTS,
    POOLED,
    fit,
    oos_table,
    rate_table,
    read_oos_table,
    summary_context,
    summary_markdown,
)
from test_stance import SETTINGS, TERMS

# x = [1, 2, 3, 4], y = [3, 5, 8, 9]: slope 10.5 / 5 = 2.1, intercept 6.25 - 2.1 x 2.5 =
# 1.0, residuals -0.1, -0.2, 0.7, -0.4, SSR 0.70, residual SD sqrt(0.70 / 2).
X, Y = [1.0, 2.0, 3.0, 4.0], [3.0, 5.0, 8.0, 9.0]
SD = math.sqrt(0.35)


def documents(test_y: float = 10.0, test_type: str = "bank_rate") -> pd.DataFrame:
    rows = [
        {"doc_id": f"mp_d{i}", "split": "lexicon_dev", "rate_type": "bank_rate", "policy_rate": x}
        for i, x in enumerate(X)
    ]
    rows.append(
        {"doc_id": "mp_t", "split": "lexicon_test", "rate_type": test_type, "policy_rate": 5.0}
    )
    frame = pd.DataFrame(rows)
    for measure in MEASURES:
        frame[measure] = [*Y, test_y]
    frame.loc[frame["doc_id"] == "mp_t", "net_stance"] = math.nan
    return frame


def pick(table: pd.DataFrame, **match) -> pd.DataFrame:
    for column, value in match.items():
        table = table[table[column] == value]
    return table


def test_fit_matches_hand_computed_line_and_rank_correlation():
    result = fit(X, Y)
    assert result.n == 4
    assert result.slope == pytest.approx(2.1)
    assert result.intercept == pytest.approx(1.0)
    assert result.residual_sd == pytest.approx(SD)
    assert result.r_squared == pytest.approx(10.5**2 / (5 * 22.75))
    assert result.spearman_rho == pytest.approx(1.0)
    assert 0 <= result.slope_p_diagnostic <= 1


def test_fit_needs_enough_documents_and_a_varying_rate():
    few = fit([1.0, 2.0], [3.0, 4.0])
    assert few.n == 2 and math.isnan(few.slope) and "fewer than" in few.note
    flat = fit([2.0, 2.0, 2.0], [1.0, 2.0, 3.0])
    assert math.isnan(flat.slope) and "policy_rate is the same" in flat.note


def test_fit_drops_undefined_measures():
    result = fit([*X, 5.0], [*Y, math.nan])
    assert result.n == 4 and result.slope == pytest.approx(2.1)
    assert fit([1.0, 2.0, 3.0], [1.0, math.nan, 2.0]).n == MIN_DOCUMENTS - 1


def test_fit_with_a_constant_measure_has_no_correlation():
    result = fit(X, [2.0, 2.0, 2.0, 2.0])
    assert result.slope == pytest.approx(0.0) and result.residual_sd == pytest.approx(0.0)
    assert math.isnan(result.spearman_rho) and math.isnan(result.spearman_p_diagnostic)
    assert "the same in every document" in result.note


def test_held_out_residuals_are_in_development_residual_sds():
    table = oos_table(documents())
    held = pick(table, design="dev_to_test", role="held_out", measure="hawkish_intensity")
    assert list(held["doc_id"]) == ["mp_t"]
    row = held.iloc[0]
    assert row["predicted"] == pytest.approx(1.0 + 2.1 * 5)
    assert row["residual"] == pytest.approx(10.0 - 11.5)
    assert row["residual_sd_units"] == pytest.approx(-1.5 / SD)
    assert row["fit_n"] == 4 and row["fit_residual_sd"] == pytest.approx(SD)


def test_development_fit_never_sees_a_held_out_document():
    first = pick(oos_table(documents(10.0)), design="dev_to_test", measure="dovish_intensity")
    second = pick(oos_table(documents(-50.0)), design="dev_to_test", measure="dovish_intensity")
    for column in ("fit_slope", "fit_intercept", "fit_residual_sd", "fit_spearman_rho"):
        assert first[column].tolist() == second[column].tolist()
    fitted = pick(first, role="fitted")
    assert set(fitted["split"]) == {"lexicon_dev"} and len(fitted) == 4


def test_all_documents_fit_together():
    rows = pick(oos_table(documents()), design="all", measure="hawkish_intensity")
    assert len(rows) == 5 and set(rows["role"]) == {"fitted"}
    assert rows["fit_n"].iloc[0] == 5
    assert rows["fit_slope"].iloc[0] == pytest.approx(fit([*X, 5.0], [*Y, 10.0]).slope)


def test_leave_one_out_predicts_each_document_from_the_others():
    frame = documents()
    rows = pick(oos_table(frame), design="loo", measure="hawkish_intensity")
    assert len(rows) == 5 and set(rows["role"]) == {"held_out"}
    xs, ys = [*X, 5.0], [*Y, 10.0]
    for i, row in enumerate(rows.itertuples()):
        rest = fit(xs[:i] + xs[i + 1 :], ys[:i] + ys[i + 1 :])
        assert row.predicted == pytest.approx(rest.intercept + rest.slope * xs[i])
        assert row.residual_sd_units == pytest.approx((ys[i] - row.predicted) / rest.residual_sd)
        assert row.fit_n == 4


def test_undefined_measure_is_noted_not_fitted():
    rows = pick(oos_table(documents()), design="all", measure="net_stance")
    assert rows["fit_n"].iloc[0] == 4
    test_row = pick(rows, doc_id="mp_t").iloc[0]
    assert math.isnan(test_row["residual"]) and "undefined" in test_row["document_note"]
    assert test_row["fit_note"] == ""
    assert rows["secondary"].all()


def test_one_rate_type_is_never_flagged_or_pooled():
    table = oos_table(documents())
    assert set(table["rate_group"]) == {"bank_rate"}
    assert not table["pooled_rate_types"].any()


def test_rate_types_are_split_and_pooling_is_flagged():
    table = oos_table(documents(test_type="repo_rate"))
    assert set(table["rate_group"]) == {"bank_rate", "repo_rate", POOLED}
    # Within bank_rate there is no held-out document; within repo_rate no development fit.
    assert pick(table, rate_group="bank_rate", design="dev_to_test", role="held_out").empty
    repo = pick(table, rate_group="repo_rate", design="dev_to_test", measure="dovish_intensity")
    assert len(repo) == 1 and repo["fit_n"].iloc[0] == 0
    assert math.isnan(repo["residual_sd_units"].iloc[0])
    assert "fewer than" in repo["fit_note"].iloc[0]
    # Across rate types, only rows that mix them are flagged.
    pooled = pick(table, rate_group=POOLED, design="dev_to_test")
    assert pick(pooled, role="held_out")["pooled_rate_types"].all()
    assert not pick(pooled, role="fitted")["pooled_rate_types"].any()
    assert pick(table, rate_group=POOLED, design="all")["pooled_rate_types"].all()
    assert not pick(table, rate_group="bank_rate")["pooled_rate_types"].any()


def test_every_p_value_is_named_diagnostic():
    table = oos_table(documents())
    p_columns = [c for c in table.columns if c.endswith("_p") or "_p_" in c]
    assert p_columns and all(c.endswith("_p_diagnostic") for c in p_columns)


def test_summary_labels_p_values_and_pooling():
    text = summary_markdown(oos_table(documents(test_type="repo_rate")), ["context line"])
    assert "- context line" in text
    assert "Spearman p (diagnostic)" in text and "slope p (diagnostic)" in text
    assert "| < 0.001 |" in text  # rho is exactly 1 on the development documents
    assert "diagnostic only" in text
    assert f"{POOLED} **pooled**" in text
    assert "| mp_t | repo_rate |" in text


def with_no_level() -> pd.DataFrame:
    """documents() and a lexicon_dev document whose policy_rate is undefined."""
    frame = documents()
    row = {"doc_id": "mp_n", "split": "lexicon_dev", "rate_type": "bank_rate"}
    row.update({"policy_rate": math.nan, **dict.fromkeys(MEASURES, 1.0)})
    return pd.concat([frame, pd.DataFrame([row])], ignore_index=True)


def test_summary_counts_only_documents_with_a_level():
    table = oos_table(with_no_level())
    context = summary_context(table, "written", "body", ["policy rate"])
    assert context[1] == (
        "Documents with a level: lexicon_dev bank_rate 4, lexicon_test bank_rate 1; "
        "no level, so in no fit and without a residual: mp_n."
    )
    assert "(policy rate)" in context[-1]
    text = summary_markdown(table, context)
    # Leave-one-out has a row for mp_n, but only the five documents with a level count.
    assert len(pick(table, design="loo", rate_group="bank_rate", measure="net_stance")) == 6
    assert "| bank_rate | net_stance | 5 |" in text
    assert pick(table, design="dev_to_test", role="fitted")["fit_n"].max() == len(X)


def test_summary_from_the_saved_table_is_the_summary_of_the_table(tmp_path):
    table = oos_table(with_no_level())
    path = tmp_path / "stance_oos.csv"
    table.to_csv(path, index=False, lineterminator="\n")
    saved = read_oos_table(path)
    assert "nan" not in set(saved["fit_note"]) | set(saved["document_note"])
    context = summary_context(table, "written", "body", ["policy rate"], "", ["mp_gone"])
    assert summary_context(saved, "written", "body", ["policy rate"], "", ["mp_gone"]) == context
    assert summary_markdown(saved, context) == summary_markdown(table, context)


def test_rate_table_reports_blank_and_invalid_cells_never_fills_them():
    registry = [
        {"doc_id": "mp_a", "policy_rate": "6.5", "rate_type": "bank_rate"},
        {"doc_id": "mp_b", "policy_rate": "", "rate_type": ""},
        {"doc_id": "mp_c", "policy_rate": "six", "rate_type": "policy_rate"},
        {"doc_id": "mp_d", "policy_rate": "nan", "rate_type": "repo_rate"},
    ]
    table, problems = rate_table(registry, ["mp_a", "mp_b", "mp_c", "mp_d", "mp_x"])
    assert table.set_index("doc_id").at["mp_a", "policy_rate"] == 6.5
    assert problems == [
        "mp_b: policy_rate is blank",
        "mp_b: rate_type is blank, not one of bank_rate, repo_rate",
        "mp_c: policy_rate 'six' is not a number",
        "mp_c: rate_type is 'policy_rate', not one of bank_rate, repo_rate",
        "mp_d: policy_rate 'nan' is not a number",
        "mp_x: not in the registry",
    ]


def test_rate_table_gives_no_level_for_a_statement_without_a_fixed_rate():
    registry = [
        {"doc_id": "mp_a", "policy_rate": "", "rate_type": "repo_rate",
         "rate_status": "no_fixed_rate"},
        {"doc_id": "mp_b", "policy_rate": "5.0", "rate_type": "repo_rate",
         "rate_status": "no_fixed_rate"},
        {"doc_id": "mp_c", "policy_rate": "5.0", "rate_type": "repo_rate",
         "rate_status": "change_undefined"},
    ]  # fmt: skip
    table, problems = rate_table(registry, ["mp_a", "mp_b", "mp_c"])
    rates = table.set_index("doc_id")["policy_rate"]
    assert math.isnan(rates["mp_a"]) and math.isnan(rates["mp_b"]) and rates["mp_c"] == 5.0
    assert problems == [
        "mp_b: policy_rate is entered, but rate_status no_fixed_rate leaves it undefined"
    ]


# The script, end to end, on a temporary project.

SPLITS = {"lexicon_dev": ["mp_d1", "mp_d2", "mp_d3", "mp_gone"], "lexicon_test": ["mp_t1"]}
TEXTS = {
    "mp_d1": ["The CRR was raised to curb inflation pressure.", "Growth was steady this year."],
    "mp_d2": ["The CRR was cut to support the economy.", "Credit growth was steady this year."],
    "mp_d3": ["The SLR was raised and tightening continued.", "The CRR was cut once again."],
    "mp_t1": ["Monetary easing continued with a cut in the CRR.", "Prices were stable."],
}


def load_script(name: str = "09_stance_oos.py"):
    path = Path(__file__).parent.parent / "scripts" / name
    spec = importlib.util.spec_from_file_location(Path(name).stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def make_project(root: Path, frozen: bool, rates: bool, terms=TERMS) -> Path:
    (root / "config").mkdir()
    (root / "interim").mkdir()
    lexicon = {
        "rules": [{"id": "R4", "window_tokens": 12}],
        "frozen": frozen,
        "terms": terms,
    }
    (root / "lexicon.yaml").write_text(yaml.safe_dump(lexicon), encoding="utf-8")
    values = {
        "paths": {"interim": "interim"},
        "scoring_scope": "body",
        "segmentation": {"segments_name": "{doc_id}.segments.parquet"},
        "registry": {"path": "registry.csv"},
        "stance": {
            "lexicon": "lexicon.yaml",
            "scores": "processed/stance_scores.csv",
            "oos_report": "reports/stance_oos.csv",
            "oos_summary": "reports/stance_oos.md",
            **SETTINGS,
        },
        "splits": SPLITS,
    }
    config = root / "config" / "config.yaml"
    config.write_text(yaml.safe_dump(values), encoding="utf-8")
    registry = []
    for i, doc_id in enumerate(["mp_d1", "mp_d2", "mp_gone", "mp_d3", "mp_t1"]):
        row = dict.fromkeys(COLUMNS, "")
        row.update(doc_id=doc_id, fy_bs=f"20{60 + i}/{61 + i}", fy_gregorian=f"x{i}")
        if rates:
            row.update(policy_rate=str(5 + i), rate_type="bank_rate")
        registry.append(row)
    write_registry(registry, root / "registry.csv")
    for doc_id, texts in TEXTS.items():
        pd.DataFrame(
            {
                "doc_id": doc_id,
                "seg_id": range(1, len(texts) + 1),
                "para_id": pd.array([1] * len(texts), dtype="Int64"),
                "text": texts,
                "is_prose": True,
                "section_id": pd.array([1] * len(texts), dtype="Int64"),
                "section": "Monetary Policy Stance",
            }
        ).to_parquet(root / "interim" / f"{doc_id}.segments.parquet", index=False)
    return config


def run(monkeypatch, config: Path) -> int:
    monkeypatch.setattr(sys, "argv", ["09_stance_oos.py", "--config", str(config)])
    return load_script().main()


def test_script_refuses_an_unfrozen_lexicon_before_reading_rates(tmp_path, monkeypatch, capsys):
    config = make_project(tmp_path, frozen=False, rates=True)
    script = load_script()

    def refuse(path):
        raise AssertionError("the registry was read before the lexicon was frozen")

    monkeypatch.setattr(script, "read_registry", refuse)
    monkeypatch.setattr(sys, "argv", ["09_stance_oos.py", "--config", str(config)])
    assert script.main() == 1
    assert "not frozen" in capsys.readouterr().err
    assert not (tmp_path / "processed").exists()


def test_script_refuses_a_lexicon_without_terms(tmp_path, monkeypatch, capsys):
    config = make_project(tmp_path, frozen=True, rates=True, terms=[])
    assert run(monkeypatch, config) == 1
    assert "no terms" in capsys.readouterr().err


def test_script_scores_nothing_while_rates_are_blank(tmp_path, monkeypatch, capsys):
    config = make_project(tmp_path, frozen=True, rates=False)
    assert run(monkeypatch, config) == 1
    err = capsys.readouterr().err
    assert "mp_t1: policy_rate is blank" in err and "mp_gone" not in err
    assert not (tmp_path / "processed").exists()


def test_script_writes_scores_report_and_summary(tmp_path, monkeypatch, capsys):
    config = make_project(tmp_path, frozen=True, rates=True)
    assert run(monkeypatch, config) == 0
    scores = pd.read_csv(tmp_path / "processed" / "stance_scores.csv", dtype={"fy_bs": str})
    assert list(scores["doc_id"]) == ["mp_d1", "mp_d2", "mp_d3", "mp_t1"]
    assert list(scores["split"]) == ["lexicon_dev"] * 3 + ["lexicon_test"]
    assert scores["lexicon_sha256"].nunique() == 1
    assert list(scores["hawkish_intensity"]) == [50.0, 0.0, 50.0, 0.0]
    # Both versions (S12); no sentence here has a rate term, so they agree.
    assert list(scores["hawkish_intensity_excluding_rate_terms"]) == [50.0, 0.0, 50.0, 0.0]
    report = pd.read_csv(tmp_path / "reports" / "stance_oos.csv")
    assert set(report["measure"]) == set(MEASURES) and set(report["version"]) == set(VERSIONS)
    assert set(report["design"]) == {"dev_to_test", "all", "loo"}
    held = pick(report, design="dev_to_test", role="held_out")
    assert set(held["doc_id"]) == {"mp_t1"}
    summary = (tmp_path / "reports" / "stance_oos.md").read_text(encoding="utf-8")
    assert "diagnostic" in summary and "mp_gone" in summary
    assert "hawkish_intensity_excluding_rate_terms" in summary
    assert "not segmented, left out: mp_gone" in capsys.readouterr().out


def test_script_never_replaces_held_out_scores_from_another_lexicon(tmp_path, monkeypatch):
    config = make_project(tmp_path, frozen=True, rates=True)
    scores = tmp_path / "processed" / "stance_scores.csv"
    scores.parent.mkdir()
    scores.write_text("doc_id,lexicon_sha256\nmp_t1,0123456789ab\n", encoding="utf-8")
    assert run(monkeypatch, config) == 1
    assert scores.read_text(encoding="utf-8") == "doc_id,lexicon_sha256\nmp_t1,0123456789ab\n"


def rewrite_summary(monkeypatch, config: Path) -> int:
    monkeypatch.setattr(sys, "argv", ["09b_stance_oos_summary.py", "--config", str(config)])
    return load_script("09b_stance_oos_summary.py").main()


def test_summary_is_rewritten_from_the_saved_table_scoring_nothing(tmp_path, monkeypatch):
    config = make_project(tmp_path, frozen=True, rates=True)
    assert run(monkeypatch, config) == 0
    saved = [tmp_path / "processed" / "stance_scores.csv", tmp_path / "reports" / "stance_oos.csv"]
    before = [path.read_bytes() for path in saved]
    summary = tmp_path / "reports" / "stance_oos.md"
    written = summary.read_text(encoding="utf-8").splitlines()
    summary.unlink()
    assert rewrite_summary(monkeypatch, config) == 0
    assert [path.read_bytes() for path in saved] == before
    rewritten = summary.read_text(encoding="utf-8").splitlines()
    assert "by scripts/09b_stance_oos_summary.py" in rewritten[2]
    # Only the line naming who wrote it differs from the summary the scoring run wrote.
    assert rewritten[:2] + rewritten[3:] == written[:2] + written[3:]
    assert "Not segmented, left out: mp_gone." in rewritten[3]


def test_summary_is_not_rewritten_for_scores_of_another_lexicon(tmp_path, monkeypatch, capsys):
    config = make_project(tmp_path, frozen=True, rates=True)
    assert rewrite_summary(monkeypatch, config) == 1
    assert "run scripts/09_stance_oos.py first" in capsys.readouterr().err
    assert run(monkeypatch, config) == 0
    scores = tmp_path / "processed" / "stance_scores.csv"
    frame = pd.read_csv(scores, dtype=str)
    frame["lexicon_sha256"] = "0123456789ab"
    frame.to_csv(scores, index=False, lineterminator="\n")
    summary = tmp_path / "reports" / "stance_oos.md"
    before = summary.read_bytes()
    assert rewrite_summary(monkeypatch, config) == 1
    assert "made with lexicon 0123456789ab" in capsys.readouterr().err
    assert summary.read_bytes() == before


def with_scope(config: Path, scope: str) -> None:
    values = yaml.safe_load(config.read_text(encoding="utf-8"))
    values["scoring_scope"] = scope
    config.write_text(yaml.safe_dump(values), encoding="utf-8")


def test_document_scope_is_the_step_4_2_check_after_the_body(tmp_path, monkeypatch, capsys):
    config = make_project(tmp_path, frozen=True, rates=True)
    with_scope(config, "document")
    # Before the primary (body) scoring exists, the check refuses.
    assert run(monkeypatch, config) == 1
    assert "score the body first" in capsys.readouterr().err
    with_scope(config, "body")
    assert run(monkeypatch, config) == 0
    body = tmp_path / "processed" / "stance_scores.csv"
    before = body.read_bytes()
    with_scope(config, "document")
    assert run(monkeypatch, config) == 0
    # The document scope writes its own outputs and leaves the body's untouched.
    assert body.read_bytes() == before
    document = pd.read_csv(tmp_path / "processed" / "stance_scores_document.csv")
    assert set(document["scoring_scope"]) == {"document"}
    assert (tmp_path / "reports" / "stance_oos_document.csv").is_file()
    assert (tmp_path / "reports" / "stance_oos_document.md").is_file()
