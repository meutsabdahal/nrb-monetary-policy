"""Tests for H2: shock list checks, Cohen's d, the seeded bootstrap, leave-one-out, the
summary, the figure and the script's refusals, and the declared variant without the risk
family (scripts/11b_h2_excluding_risk.py), on synthetic scores and texts only."""

import importlib.util
import math
import sys
from pathlib import Path

import pandas as pd
import pytest
import yaml

from nrbnlp.h2 import (
    ALL_SHOCKS,
    MEASURES,
    TESTED,
    VARIANT,
    VARIANT_NAME,
    bootstrap_interval,
    cohens_d,
    comparisons,
    exploratory_markdown,
    measure_roles,
    neighbour_differences,
    plot_uncertainty,
    shock_problems,
    summary_markdown,
    time_trend,
    uncertainty_figure,
    variant_markdown,
    without_words,
    words_label,
)
from nrbnlp.lm_scoring import score
from nrbnlp.registry import COLUMNS, write_registry

BOOTSTRAP = {"bootstrap_seed": 7, "bootstrap_draws": 2000, "interval": 0.95}
# The configured roles (h2.modal_confidence: descriptive), and both measures tested.
ROLES = {"uncertainty_prop": "tested", "modal_confidence": "descriptive"}
BOTH_TESTED = {"uncertainty_prop": "tested", "modal_confidence": "tested"}
SHOCKS = {"quake": ["mp_c"], "virus": ["mp_f", "mp_g"]}
UNCERTAINTY = {"mp_a": 0.004, "mp_b": 0.005, "mp_c": 0.009, "mp_d": 0.0045, "mp_e": 0.0035,
               "mp_f": 0.007, "mp_g": 0.006, "mp_h": 0.004}  # fmt: skip


def scores() -> pd.DataFrame:
    ids = list(UNCERTAINTY)
    return pd.DataFrame(
        {
            "doc_id": ids,
            "fy_bs": [f"20{66 + i}/{67 + i}" for i in range(len(ids))],
            "uncertainty_prop": [UNCERTAINTY[d] for d in ids],
            "modal_confidence": [0.9 - 10 * UNCERTAINTY[d] for d in ids],
        }
    )


def registry_rows(**changes) -> list[dict[str, str]]:
    rows = []
    for doc_id, fy in zip(scores()["doc_id"], scores()["fy_bs"], strict=True):
        row = dict.fromkeys(COLUMNS, "")
        row.update(doc_id=doc_id, fy_bs=fy, release_date="2030-07-15")
        row.update(changes.get(doc_id, {}))
        rows.append(row)
    return rows


def pick(table: pd.DataFrame, **match) -> pd.DataFrame:
    for column, value in match.items():
        table = table[table[column] == value]
    return table


# Shock lists


def test_ready_shock_lists_have_no_problems():
    periods = {"shock": SHOCKS, "confirmed": True}
    assert shock_problems(periods, registry_rows(), scores()["doc_id"]) == []


def test_shock_lists_are_never_used_before_the_user_confirms_them():
    periods = {"shock": SHOCKS, "confirmed": False}
    problems = shock_problems(periods, registry_rows(), scores()["doc_id"])
    assert len(problems) == 1 and "periods.confirmed is not true" in problems[0]


def test_every_shock_list_problem_is_reported():
    periods = {
        "shock": {"quake": [], "virus": ["mp_f", "mp_z", "mp_b", "mp_x"], "other": ["mp_f"]},
        "confirmed": True,
    }
    registry = registry_rows(mp_b={"release_date": ""}) + [
        {**dict.fromkeys(COLUMNS, ""), "doc_id": "mp_x", "release_date": "2030-07-15"}
    ]
    assert shock_problems(periods, registry, scores()["doc_id"]) == [
        "periods.shock.quake is empty: the user lists its doc_ids",
        "mp_z (virus) is not in the registry",
        "mp_b (virus) has no release_date in the registry",
        "mp_x (virus) has no LM scores",
        "mp_f is in both virus and other",
    ]
    assert "periods.shock lists no shock" in shock_problems(
        {"shock": {}, "confirmed": True}, registry_rows(), []
    )


# Cohen's d and the bootstrap


def test_cohens_d_matches_a_hand_computation():
    # Means 5 and 2; squared deviations 2 and 2; pooled variance 4 / 3.
    assert cohens_d([4.0, 6.0], [1.0, 2.0, 3.0]) == pytest.approx(3 / math.sqrt(4 / 3))
    assert cohens_d([1.0, 2.0, 3.0], [4.0, 6.0]) == pytest.approx(-3 / math.sqrt(4 / 3))


def test_cohens_d_with_one_shock_statement_uses_the_stable_spread():
    assert cohens_d([5.0], [1.0, 2.0, 3.0]) == pytest.approx(3.0)


def test_cohens_d_is_undefined_without_spread_or_documents():
    assert math.isnan(cohens_d([2.0], [2.0, 2.0]))
    assert math.isnan(cohens_d([1.0], [2.0]))
    assert math.isnan(cohens_d([], [1.0, 2.0, 3.0]))


def test_bootstrap_is_reproducible_from_its_seed():
    shock, stable = [4.0, 6.0, 5.5, 4.5], [1.0, 2.0, 3.0, 2.5, 1.5, 3.5]
    first = bootstrap_interval(shock, stable, 2000, 7, 0.95)
    assert bootstrap_interval(shock, stable, 2000, 7, 0.95) == first
    assert bootstrap_interval(shock, stable, 2000, 8, 0.95) != first
    low, high, undefined = first
    assert low < cohens_d(shock, stable) < high and undefined == 0


def test_bootstrap_counts_draws_without_a_d():
    # Draws that pick only the three 1.0s have pooled SD 0.
    low, high, undefined = bootstrap_interval([5.0], [1.0, 1.0, 1.0, 2.0], 2000, 7, 0.95)
    assert undefined > 0 and math.isfinite(low) and math.isfinite(high)
    assert bootstrap_interval([2.0], [2.0, 2.0], 100, 7, 0.95)[:2] != (0, 0)
    assert all(math.isnan(v) for v in bootstrap_interval([2.0], [2.0, 2.0], 100, 7, 0.95)[:2])


# Comparisons and leave-one-out


def test_each_shock_and_all_shocks_against_the_same_stable_group():
    effects, _ = comparisons(scores(), SHOCKS, BOOTSTRAP, ROLES)
    assert set(effects["measure"]) == set(MEASURES)
    rows = pick(effects, measure="uncertainty_prop").set_index("comparison")
    assert list(rows.index) == [ALL_SHOCKS, "quake", "virus"]
    assert list(rows["n_shock"]) == [3, 1, 2]
    assert set(rows["n_stable"]) == {5}  # never a statement of the other shock
    stable = [0.004, 0.005, 0.0045, 0.0035, 0.004]
    assert rows.at["virus", "cohens_d"] == pytest.approx(cohens_d([0.007, 0.006], stable))
    assert rows.at["virus", "mean_stable"] == pytest.approx(sum(stable) / 5)
    assert rows.at[ALL_SHOCKS, "shock_doc_ids"] == "mp_c;mp_f;mp_g"
    assert "one shock statement" in rows.at["quake", "note"]


def test_each_comparison_draws_from_its_own_seeded_generator():
    effects, _ = comparisons(scores(), SHOCKS, BOOTSTRAP, ROLES)
    row = pick(effects, measure="uncertainty_prop", comparison="virus").iloc[0]
    stable = [0.004, 0.005, 0.0045, 0.0035, 0.004]
    low, high, _ = bootstrap_interval([0.007, 0.006], stable, 2000, 7, 0.95)
    assert (row["ci_low"], row["ci_high"]) == (low, high)
    assert row["bootstrap_seed"] == 7 and row["bootstrap_draws"] == 2000


def test_leave_one_out_drops_every_statement_and_names_sign_flips():
    frame = pd.DataFrame(
        {
            "doc_id": ["s1", "s2", "s3", "s4", "s5", "big", "small"],
            "fy_bs": ["1", "2", "3", "4", "5", "6", "7"],
            "uncertainty_prop": [1.0, 1.2, 0.8, 1.1, 0.9, 3.0, 0.5],
            "modal_confidence": [0.9] * 7,
        }
    )
    effects, loo = comparisons(frame, {"shock": ["big", "small"]}, BOOTSTRAP, BOTH_TESTED)
    rows = pick(loo, measure="uncertainty_prop", comparison="shock")
    assert sorted(rows["dropped"]) == ["big", "s1", "s2", "s3", "s4", "s5", "small"]
    assert set(pick(rows, dropped="big")["dropped_from"]) == {"shock"}
    # Without "big" the shock mean falls below stable: d changes sign.
    effect = pick(effects, measure="uncertainty_prop", comparison="shock").iloc[0]
    assert effect["cohens_d"] > 0 and effect["loo_sign_flipped_by"] == "big"
    assert effect["loo_d_min"] < 0 < effect["loo_d_max"]
    constant = pick(effects, measure="modal_confidence", comparison="shock").iloc[0]
    assert math.isnan(constant["cohens_d"]) and constant["loo_sign_flipped_by"] == ""


# Measure roles (h2.modal_confidence)


def test_only_uncertainty_is_always_tested():
    assert measure_roles({"modal_confidence": "descriptive"}) == ROLES
    assert measure_roles({"modal_confidence": "tested"}) == BOTH_TESTED
    for value in (None, "exploratory"):
        with pytest.raises(ValueError, match="h2.modal_confidence"):
            measure_roles({"modal_confidence": value})


def test_a_descriptive_measure_has_means_and_sds_only():
    effects, loo = comparisons(scores(), SHOCKS, BOOTSTRAP, ROLES)
    rows = pick(effects, measure="modal_confidence").set_index("comparison")
    assert set(rows["role"]) == {"descriptive"}
    assert list(rows["n_shock"]) == [3, 1, 2]
    stable = [0.9 - 10 * v for v in (0.004, 0.005, 0.0045, 0.0035, 0.004)]
    assert rows.at["virus", "mean_stable"] == pytest.approx(sum(stable) / 5)
    assert rows.at["virus", "sd_shock"] == pytest.approx(pd.Series([0.83, 0.84]).std())
    for column in ("cohens_d", "ci_low", "ci_high", "loo_d_min", "loo_d_max"):
        assert rows[column].isna().all(), column
    assert "not tested" in rows.at["virus", "note"]
    assert set(loo["measure"]) == {"uncertainty_prop"}
    tested = pick(effects, measure="uncertainty_prop")
    assert set(tested["role"]) == {"tested"} and tested["cohens_d"].notna().all()


def test_a_tested_modal_confidence_is_compared_as_uncertainty_is():
    effects, loo = comparisons(scores(), SHOCKS, BOOTSTRAP, BOTH_TESTED)
    row = pick(effects, measure="modal_confidence", comparison="virus").iloc[0]
    stable = [0.9 - 10 * v for v in (0.004, 0.005, 0.0045, 0.0035, 0.004)]
    assert row["cohens_d"] == pytest.approx(cohens_d([0.83, 0.84], stable))
    assert set(loo["measure"]) == set(MEASURES)


def test_summary_names_both_measures_the_interval_and_flips():
    effects, _ = comparisons(scores(), SHOCKS, BOOTSTRAP, ROLES)
    text = summary_markdown(effects, ["context line"], "fig.png")
    assert "## uncertainty_prop" in text and "## modal_confidence (descriptive, not tested)" in text
    assert "- context line" in text and "percentile bootstrap" in text
    assert "| quake | 1 | 5 |" in text and "flipped by" in text.lower()
    assert "Tested in H2: uncertainty_prop." in text
    descriptive = text.split("## modal_confidence")[1]
    assert "SD shock" in descriptive and "| d |" not in descriptive
    both = summary_markdown(comparisons(scores(), SHOCKS, BOOTSTRAP, BOTH_TESTED)[0], [], "f.png")
    assert "## modal_confidence\n" in both
    assert "Tested in H2: uncertainty_prop, modal_confidence." in both


def calendar() -> pd.DataFrame:
    """Ten fiscal years, the last two without scores, so they are gaps."""
    return pd.DataFrame(
        {
            "doc_id": [f"mp_{i}" for i in range(10)],
            "fy_bs": [f"20{66 + i}/{67 + i}" for i in range(10)],
            "fy_gregorian": [f"20{9 + i:02d}/{10 + i:02d}" for i in range(10)],
            "rate_type": ["bank_rate"] * 4 + ["repo_rate"] * 6,
        }
    )


def test_figure_is_written(tmp_path):
    path = tmp_path / "figures" / "h2.png"
    plot_uncertainty(calendar(), scores(), SHOCKS, path)
    assert path.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"


def test_figure_marks_shocks_and_trend_and_covers_no_data_with_text():
    import matplotlib.pyplot as plt
    from matplotlib.colors import to_hex

    from nrbnlp import plotstyle as ps
    from nrbnlp.figures import overlaps

    figure = uncertainty_figure(calendar(), scores(), SHOCKS, "body")
    assert overlaps(figure) == []
    axis = figure.axes[0]
    assert axis.get_ylabel() == "Percent of body words" == words_label("body")
    assert words_label("document") == "Percent of prose words"
    assert {t.get_text() for t in axis.texts} == {"quake", "virus"}
    legend = [t.get_text() for t in figure.legends[0].get_texts()]
    assert legend == ["Bank-rate era", "Repo-rate era", "Shock statement", "Trend (exploratory)"]
    # The shock statements, and only they, take the shock colour.
    shocked = [line for line in axis.lines if len(line.get_xdata()) == 1
               and to_hex(line.get_markerfacecolor()) == ps.SHOCK]  # fmt: skip
    assert sorted(int(line.get_xdata()[0]) for line in shocked) == [2, 5, 6]
    assert axis.yaxis.get_major_formatter()(0.4, 0) == "0.4%"
    plt.close(figure)


# The script, end to end, on a temporary project.


def load_script():
    path = Path(__file__).parent.parent / "scripts" / "11_h2.py"
    spec = importlib.util.spec_from_file_location("h2_script", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def make_project(
    root: Path,
    confirmed: bool,
    frame: pd.DataFrame | None = None,
    modal_confidence: str = "descriptive",
) -> Path:
    (root / "config").mkdir()
    values = {
        "scoring_scope": "body",
        "registry": {"path": "registry.csv"},
        "lm": {"path": "processed/lm_scores.csv"},
        "periods": {"shock": SHOCKS, "confirmed": confirmed},
        "h2": {
            **BOOTSTRAP,
            "modal_confidence": modal_confidence,
            "effects": "reports/h2_effects.csv",
            "leave_one_out": "reports/h2_leave_one_out.csv",
            "summary": "reports/h2_summary.md",
            "figure": "reports/figures/h2.png",
        },
    }
    config = root / "config" / "config.yaml"
    config.write_text(yaml.safe_dump(values), encoding="utf-8")
    write_registry(registry_rows(), root / "registry.csv")
    (root / "processed").mkdir()
    (scores() if frame is None else frame).to_csv(root / "processed" / "lm_scores.csv", index=False)
    return config


def run(monkeypatch, config: Path) -> int:
    monkeypatch.setattr(sys, "argv", ["11_h2.py", "--config", str(config)])
    return load_script().main()


def test_script_reads_no_measure_before_the_shock_lists_are_confirmed(
    tmp_path, monkeypatch, capsys
):
    # The scores file holds ids only: reading a measure would raise, not refuse.
    config = make_project(tmp_path, confirmed=False, frame=scores()[["doc_id"]])
    assert run(monkeypatch, config) == 1
    assert "periods.confirmed is not true" in capsys.readouterr().err
    assert not (tmp_path / "reports").exists()


def test_script_writes_every_output(tmp_path, monkeypatch, capsys):
    config = make_project(tmp_path, confirmed=True)
    assert run(monkeypatch, config) == 0
    reports = tmp_path / "reports"
    effects = pd.read_csv(reports / "h2_effects.csv")
    assert len(effects) == len(MEASURES) * 3
    assert (reports / "h2_leave_one_out.csv").is_file()
    summary = (reports / "h2_summary.md").read_text(encoding="utf-8")
    assert "seed 7" in summary and "quake mp_c" in summary
    assert (reports / "figures" / "h2.png").is_file()
    assert "wrote" in capsys.readouterr().out


@pytest.mark.parametrize("role", ["descriptive", "tested"])
def test_script_reads_the_role_of_modal_confidence_from_config(tmp_path, monkeypatch, role):
    config = make_project(tmp_path, confirmed=True, modal_confidence=role)
    assert run(monkeypatch, config) == 0
    effects = pd.read_csv(tmp_path / "reports" / "h2_effects.csv")
    modal = pick(effects, measure="modal_confidence")
    assert set(modal["role"]) == {role}
    assert modal["cohens_d"].notna().all() == (role == "tested")
    loo = pd.read_csv(tmp_path / "reports" / "h2_leave_one_out.csv")
    assert ("modal_confidence" in set(loo["measure"])) == (role == "tested")
    summary = (tmp_path / "reports" / "h2_summary.md").read_text(encoding="utf-8")
    assert f"modal_confidence {role}" in summary


# The declared variant: uncertainty without the risk family.

UNCERTAINTY_WORDS = frozenset({"RISK", "RISKS", "RISKY", "UNCERTAIN", "PERHAPS", "MAY"})
FAMILY = ["RISK", "RISKS", "RISKY"]


def test_without_words_counts_as_lm_does_and_leaves_out_the_family():
    texts = ["The risk is uncertain.", "Risks may rise, risky as it is."]
    row = without_words(texts, UNCERTAINTY_WORDS, FAMILY, None)
    # 4 + 7 words; RISK, UNCERTAIN, RISKS, MAY and RISKY are uncertainty, 3 in the family.
    assert row["total_words"] == 11 and row["uncertainty_count"] == 5
    assert row["risk_family_count"] == 3
    assert row[VARIANT] == pytest.approx(2 / 11)
    dictionary = {"Uncertainty": UNCERTAINTY_WORDS}
    scored = score(texts, dictionary, may_month=None)
    assert (scored["total_words"], scored["uncertainty_count"]) == (11, 5)
    assert math.isnan(without_words([], UNCERTAINTY_WORDS, FAMILY, None)[VARIANT])


def test_comparisons_run_only_the_measures_asked_for():
    frame = scores().assign(**{VARIANT: lambda f: f["uncertainty_prop"] / 2})
    effects, loo = comparisons(frame, SHOCKS, BOOTSTRAP, {VARIANT: "variant"}, measures=(VARIANT,))
    assert set(effects["measure"]) == {VARIANT} and set(effects["role"]) == {"variant"}
    assert len(effects) == 3 and set(loo["measure"]) == {VARIANT}
    # Halving every value leaves d as it was for uncertainty_prop.
    primary, _ = comparisons(frame, SHOCKS, BOOTSTRAP, ROLES)
    tested = pick(primary, measure=TESTED).set_index("comparison")["cohens_d"]
    assert effects.set_index("comparison")["cohens_d"].to_dict() == pytest.approx(tested.to_dict())
    text = variant_markdown(effects, ["context line"])
    assert text.startswith("# H2 variant: uncertainty excluding the risk family")
    assert f"## {VARIANT}" in text and "replaces nothing" in text and "- context line" in text


DICTIONARY = "Word,Uncertainty,Negative\n" + "".join(
    f"{word},2009,0\n" for word in sorted(UNCERTAINTY_WORDS)
)


def variant_texts(i: int) -> list[str]:
    risks = ["Credit risk rose."] * (i % 3) + ["Risky loans grew."] * (i % 2)
    return ["The outlook is uncertain and perhaps weak.", *risks, "Growth was steady."]


def make_variant_project(root: Path, confirmed: bool = True, declared: bool = True) -> Path:
    (root / "config").mkdir()
    (root / "interim").mkdir()
    (root / "processed").mkdir()
    (root / "lm.csv").write_text(DICTIONARY, encoding="utf-8")
    rows = []
    for i, (doc_id, fy) in enumerate(zip(scores()["doc_id"], scores()["fy_bs"], strict=True)):
        texts = variant_texts(i)
        pd.DataFrame({"doc_id": doc_id, "seg_id": range(1, len(texts) + 1),
                      "para_id": pd.array([1] * len(texts), dtype="Int64"), "text": texts,
                      "is_prose": True, "section_id": pd.array([1] * len(texts), dtype="Int64"),
                      "section": "Monetary Policy Stance"}).to_parquet(
            root / "interim" / f"{doc_id}.segments.parquet", index=False)  # fmt: skip
        found = score(texts, {"Uncertainty": UNCERTAINTY_WORDS}, may_month=None)
        rows.append({"doc_id": doc_id, "fy_bs": fy, **found})
    pd.DataFrame(rows).to_csv(root / "processed" / "lm_scores.csv", index=False)
    write_registry(registry_rows(), root / "registry.csv")
    values = {
        "scoring_scope": "body",
        "paths": {"interim": "interim"},
        "segmentation": {"segments_name": "{doc_id}.segments.parquet"},
        "registry": {"path": "registry.csv"},
        "lm": {"path": "processed/lm_scores.csv", "dictionary": "lm.csv",
               "positive_years_only": True, "exclude_may_month": False},
        "periods": {"shock": SHOCKS, "confirmed": confirmed},
        "h2": {**BOOTSTRAP, "summary": "reports/h2_summary.md"},
        "sensitivity": {
            "variants": ["window", *([VARIANT_NAME] if declared else [])],
            "risk_family": FAMILY,
            "risk_variant": {
                "scores": "reports/variant_scores.csv",
                "effects": "reports/variant_effects.csv",
                "leave_one_out": "reports/variant_loo.csv",
                "summary": "reports/variant.md",
            },
        },
    }  # fmt: skip
    config = root / "config" / "config.yaml"
    config.write_text(yaml.safe_dump(values), encoding="utf-8")
    return config


def run_variant(monkeypatch, config: Path) -> int:
    path = Path(__file__).parent.parent / "scripts" / "11b_h2_excluding_risk.py"
    spec = importlib.util.spec_from_file_location("h2_variant_script", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setattr(sys, "argv", ["11b_h2_excluding_risk.py", "--config", str(config)])
    return module.main()


def test_variant_script_writes_its_own_outputs_only(tmp_path, monkeypatch):
    config = make_variant_project(tmp_path)
    assert run_variant(monkeypatch, config) == 0
    reports = tmp_path / "reports"
    assert sorted(p.name for p in reports.iterdir()) == [
        "variant.md", "variant_effects.csv", "variant_loo.csv", "variant_scores.csv",
    ]  # fmt: skip
    table = pd.read_csv(reports / "variant_scores.csv")
    expected = [i % 3 + i % 2 for i in range(len(table))]
    assert list(table["risk_family_count"]) == expected
    kept = (table["uncertainty_count"] - table["risk_family_count"]) / table["total_words"]
    assert list(table[VARIANT]) == pytest.approx(list(kept))
    effects = pd.read_csv(reports / "variant_effects.csv")
    assert set(effects["measure"]) == {VARIANT} and len(effects) == 3
    summary = (reports / "variant.md").read_text(encoding="utf-8")
    assert "without RISK, RISKS, RISKY" in summary and "reproduces" in summary


def test_variant_script_runs_only_when_declared(tmp_path, monkeypatch, capsys):
    config = make_variant_project(tmp_path, declared=False)
    assert run_variant(monkeypatch, config) == 0
    assert "does not list uncertainty_excluding_risk" in capsys.readouterr().out
    assert not (tmp_path / "reports").exists()


def test_variant_script_refuses_unconfirmed_shock_lists(tmp_path, monkeypatch, capsys):
    config = make_variant_project(tmp_path, confirmed=False)
    assert run_variant(monkeypatch, config) == 1
    assert "periods.confirmed is not true" in capsys.readouterr().err
    assert not (tmp_path / "reports").exists()


def test_variant_script_refuses_lm_counts_it_cannot_reproduce(tmp_path, monkeypatch, capsys):
    config = make_variant_project(tmp_path)
    path = tmp_path / "processed" / "lm_scores.csv"
    frame = pd.read_csv(path)
    frame.loc[0, "uncertainty_count"] += 1
    frame.to_csv(path, index=False)
    assert run_variant(monkeypatch, config) == 1
    assert "does not reproduce" in capsys.readouterr().err
    assert not (tmp_path / "reports").exists()


# Exploratory, not a test of H2: the time trend and each shock against its neighbours.


def test_time_trend_is_spearman_with_the_fiscal_year():
    frame = scores()
    rising = frame.assign(uncertainty_prop=[0.001 * (i + 1) for i in range(len(frame))])
    assert time_trend(rising) == (len(frame), pytest.approx(1.0))
    falling = rising.assign(uncertainty_prop=rising["uncertainty_prop"][::-1].to_numpy())
    assert time_trend(falling)[1] == pytest.approx(-1.0)
    missing = rising.assign(uncertainty_prop=[math.nan] + list(rising["uncertainty_prop"][1:]))
    assert time_trend(missing)[0] == len(frame) - 1


def test_each_shock_against_its_neighbours_skipping_other_shocks():
    table = neighbour_differences(scores(), SHOCKS, 2).set_index("doc_id")
    # mp_c (2068/69): mp_a and mp_b before, mp_d and mp_e after.
    quake = table.loc["mp_c"]
    assert (quake["before"], quake["after"]) == ("mp_a;mp_b", "mp_d;mp_e")
    assert quake["mean_neighbours"] == pytest.approx((0.004 + 0.005 + 0.0045 + 0.0035) / 4)
    assert quake["difference"] == pytest.approx(0.009 - 0.00425)
    assert quake["note"] == ""
    # mp_f and mp_g skip each other and mp_c; only mp_h comes after either.
    for doc_id, value in (("mp_f", 0.007), ("mp_g", 0.006)):
        row = table.loc[doc_id]
        assert (row["before"], row["after"]) == ("mp_d;mp_e", "mp_h")
        assert row["mean_after"] == pytest.approx(0.004)
        assert row["difference"] == pytest.approx(value - (0.0045 + 0.0035 + 0.004) / 3)
        assert row["note"] == "fewer than 2 after"


def test_exploratory_summary_is_labelled_and_has_no_p_value():
    table = neighbour_differences(scores(), SHOCKS, 2)
    text = exploratory_markdown(time_trend(scores()), table, ["context line"])
    assert text.startswith("# Exploratory, not a test of H2")
    assert "conceived after the H2 result had been seen" in text
    assert "no p-value is computed or reported" in text
    assert "p (diagnostic)" not in text and "p-value" not in text.replace("no p-value", "")
    assert "| quake | mp_c |" in text and "over 8 statements" in text


def run_exploratory(monkeypatch, config: Path) -> int:
    path = Path(__file__).parent.parent / "scripts" / "11c_h2_exploratory.py"
    spec = importlib.util.spec_from_file_location("h2_exploratory_script", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setattr(sys, "argv", ["11c_h2_exploratory.py", "--config", str(config)])
    return module.main()


def with_exploratory(config: Path) -> Path:
    values = yaml.safe_load(config.read_text(encoding="utf-8"))
    values["h2"]["exploratory"] = {
        "neighbours": 2, "table": "reports/explore.csv", "summary": "reports/explore.md",
    }  # fmt: skip
    config.write_text(yaml.safe_dump(values), encoding="utf-8")
    return config


def test_exploratory_script_writes_its_table_and_summary(tmp_path, monkeypatch):
    config = with_exploratory(make_project(tmp_path, confirmed=True))
    assert run_exploratory(monkeypatch, config) == 0
    table = pd.read_csv(tmp_path / "reports" / "explore.csv")
    assert list(table["doc_id"]) == ["mp_c", "mp_f", "mp_g"]
    summary = (tmp_path / "reports" / "explore.md").read_text(encoding="utf-8")
    assert "Neighbours: 2 before and 2 after" in summary
    assert sorted(p.name for p in (tmp_path / "reports").iterdir()) == ["explore.csv", "explore.md"]


def test_exploratory_script_refuses_unconfirmed_shock_lists(tmp_path, monkeypatch, capsys):
    config = with_exploratory(make_project(tmp_path, confirmed=False, frame=scores()[["doc_id"]]))
    assert run_exploratory(monkeypatch, config) == 1
    assert "periods.confirmed is not true" in capsys.readouterr().err
    assert not (tmp_path / "reports").exists()
