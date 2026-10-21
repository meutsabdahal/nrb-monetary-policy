"""Tests for H1: registry facts, eras, correlations, leave-one-out, the summary, the
timeline and scatter figures and the script's refusals, on synthetic documents and rates
only."""

import importlib.util
import math
import sys
from pathlib import Path

import pandas as pd
import pytest
import yaml
from scipy import stats

from nrbnlp import plotstyle as ps
from nrbnlp.figures import overlaps
from nrbnlp.h1 import (
    EXPLORATORY,
    OVERALL,
    PRIMARY,
    associations,
    correlate,
    direction_means,
    eras,
    leave_one_out,
    plot_scatter,
    plot_timeline,
    rate_type_changes,
    registry_facts,
    scatter_figure,
    summary_markdown,
    timeline_figure,
)
from nrbnlp.registry import COLUMNS, write_registry
from nrbnlp.stance import VERSIONS, load_lexicon, versioned
from nrbnlp.stance_oos import BASE_MEASURES, MEASURES
from test_stance import EXCLUDING, SETTINGS, TERMS

# Eight fiscal years: bank_rate for five, then repo_rate for three. mp_c is not scored.
FACTS = [
    ("mp_a", "2066/67", "6.5", "bank_rate", "0", "hold"),
    ("mp_b", "2067/68", "7.0", "bank_rate", "50", "hike"),
    ("mp_c", "2068/69", "7.0", "bank_rate", "0", "hold"),
    ("mp_d", "2069/70", "8.0", "bank_rate", "100", "hike"),
    ("mp_e", "2070/71", "7.5", "bank_rate", "-50", "cut"),
    ("mp_f", "2071/72", "5.0", "repo_rate", "-250", "cut"),
    ("mp_g", "2072/73", "5.5", "repo_rate", "50", "hike"),
    ("mp_h", "2073/74", "4.5", "repo_rate", "-100", "cut"),
]
SCORED = ["mp_a", "mp_b", "mp_d", "mp_e", "mp_f", "mp_g", "mp_h"]
HAWKISH = {"mp_a": 2.0, "mp_b": 3.0, "mp_d": 5.0, "mp_e": 4.0, "mp_f": 1.0, "mp_g": 2.5,
           "mp_h": 0.5}  # fmt: skip


def registry(**blank) -> list[dict[str, str]]:
    rows = []
    for doc_id, fy, rate, kind, change, direction in FACTS:
        row = dict.fromkeys(COLUMNS, "")
        row.update(
            doc_id=doc_id,
            fy_bs=fy,
            policy_rate=rate,
            rate_type=kind,
            rate_change_bp=change,
            rate_direction=direction,
        )
        row.update(blank.get(doc_id, {}))
        rows.append(row)
    return rows


def documents() -> pd.DataFrame:
    facts, problems = registry_facts(registry(), SCORED)
    assert problems == []
    scores = pd.DataFrame(
        {
            "doc_id": SCORED,
            "split": "lexicon_test",
            "hawkish_intensity": [HAWKISH[d] for d in SCORED],
            "dovish_intensity": [6 - HAWKISH[d] for d in SCORED],
            "net_stance": [math.nan if d == "mp_h" else HAWKISH[d] / 5 - 0.5 for d in SCORED],
        }
    )
    for measure in BASE_MEASURES:
        # Without the rate terms: here, one hawkish segment per 100 fewer.
        shift = -1.0 if measure == "hawkish_intensity" else 0.0
        scores[versioned(measure, EXCLUDING)] = scores[measure] + shift
    return scores.merge(facts, on="doc_id").sort_values("fy_bs").reset_index(drop=True)


def pick(table: pd.DataFrame, **match) -> pd.DataFrame:
    for column, value in match.items():
        table = table[table[column] == value]
    return table


# Registry facts, eras and the next change


def test_registry_facts_give_eras_and_the_next_change():
    facts, problems = registry_facts(registry(), SCORED)
    assert problems == []
    by_id = facts.set_index("doc_id")
    assert by_id.at["mp_a", "era"] == "bank_rate 2066/67 to 2070/71"
    assert by_id.at["mp_h", "era"] == "repo_rate 2071/72 to 2073/74"
    # The next change comes from the next fiscal year's row, scored or not.
    assert by_id.at["mp_b", "next_rate_change_bp"] == 0.0  # mp_c, not scored
    assert by_id.at["mp_e", "next_rate_change_bp"] == -250.0
    assert by_id.at["mp_e", "next_crosses_rate_type"]
    assert not by_id.at["mp_d", "next_crosses_rate_type"]
    assert math.isnan(by_id.at["mp_h", "next_rate_change_bp"])
    assert not by_id.at["mp_h", "next_crosses_rate_type"]


def test_registry_problems_are_reported_never_filled():
    rows = registry(
        mp_b={"policy_rate": ""},
        mp_c={"rate_change_bp": "x", "governor": ""},
        mp_d={"rate_type": "policy_rate", "rate_direction": "up"},
    )
    facts, problems = registry_facts(rows, ["mp_b", "mp_d", "mp_z"])
    assert problems == [
        "mp_z: not in the registry",
        "mp_b: policy_rate is blank",
        # mp_c is not scored, but its rate_change_bp is mp_b's next change.
        "mp_c: rate_change_bp 'x' is not a number",
        "mp_d: rate_direction 'up' is not one of hike, cut, hold",
        "mp_d: rate_type 'policy_rate' is not one of bank_rate, repo_rate",
    ]
    assert math.isnan(facts.set_index("doc_id").at["mp_b", "policy_rate"])


NO_LEVEL = {"rate_status": "no_fixed_rate", "policy_rate": "", "rate_change_bp": "",
            "rate_direction": ""}  # fmt: skip
NO_CHANGE = {"rate_status": "change_undefined", "rate_change_bp": "", "rate_direction": ""}


def test_a_statement_without_a_level_is_no_problem_and_never_filled():
    facts, problems = registry_facts(registry(mp_f=NO_LEVEL, mp_g=NO_CHANGE), SCORED)
    assert problems == []
    by_id = facts.set_index("doc_id")
    assert math.isnan(by_id.at["mp_f", "policy_rate"])
    assert math.isnan(by_id.at["mp_f", "rate_change_bp"])
    assert by_id.at["mp_g", "policy_rate"] == 5.5
    assert math.isnan(by_id.at["mp_g", "rate_change_bp"])
    # An undefined change is the previous statement's next change as a missing value.
    assert math.isnan(by_id.at["mp_e", "next_rate_change_bp"])
    assert math.isnan(by_id.at["mp_f", "next_rate_change_bp"])
    # It keeps its rate_type, so it stays in its era.
    assert by_id.at["mp_f", "era"] == "repo_rate 2071/72 to 2073/74"


def test_a_cell_entered_against_its_rate_status_is_a_problem():
    rows = registry(mp_f={"rate_status": "no_fixed_rate"}, mp_g={"rate_status": "floating"})
    _, problems = registry_facts(rows, SCORED)
    assert problems == [
        "mp_f: policy_rate is entered, but rate_status no_fixed_rate leaves it undefined",
        "mp_f: rate_change_bp is entered, but rate_status no_fixed_rate leaves it undefined",
        "mp_f: rate_direction is entered, but rate_status no_fixed_rate leaves it undefined",
        "mp_g: rate_status 'floating' is not one of fixed, no_fixed_rate, change_undefined",
    ]


def test_level_tests_skip_a_statement_without_a_level():
    scored = documents()
    facts, _ = registry_facts(registry(mp_f=NO_LEVEL), SCORED)
    without = scored.drop(columns=list(facts.columns[2:])).merge(facts, on="doc_id")
    table, _ = associations(without)
    level = pick(table, target="policy_rate", group=OVERALL, measure="hawkish_intensity")
    assert level["n"].iloc[0] == 6  # 7 scored, mp_f has no level
    following = pick(table, target="next_rate_change_bp", group=OVERALL,
                     measure="hawkish_intensity")  # fmt: skip
    assert following["n"].iloc[0] == 5  # mp_h has no next; mp_e's next is mp_f's, undefined


def test_eras_are_runs_of_consecutive_years():
    labels = eras(
        ["bank_rate", "bank_rate", "repo_rate", "bank_rate", ""], ["1", "2", "3", "4", "5"]
    )
    assert labels == [
        "bank_rate 1 to 2",
        "bank_rate 1 to 2",
        "repo_rate 3 to 3",
        "bank_rate 4 to 4",
        None,
    ]


UNAVAILABLE = {"pdf_status": "unavailable", "pdf_status_reason": "no PDF"}
NO_FACTS = dict.fromkeys(("policy_rate", "rate_type", "rate_change_bp", "rate_direction"), "")


def test_an_unavailable_statement_is_never_required_and_never_ends_an_era():
    # mp_c, after the scored mp_b, has no facts: not a problem, no era, and the bank_rate
    # era runs on past it.
    facts, problems = registry_facts(registry(mp_c={**UNAVAILABLE, **NO_FACTS}), SCORED)
    assert problems == []
    by_doc = facts.set_index("doc_id")
    assert pd.isna(by_doc.at["mp_c", "era"])
    assert set(by_doc.loc[["mp_a", "mp_b", "mp_d", "mp_e"], "era"]) == {
        "bank_rate 2066/67 to 2070/71"
    }
    assert math.isnan(by_doc.at["mp_b", "next_rate_change_bp"])
    assert not by_doc.at["mp_b", "next_crosses_rate_type"]


def test_an_unavailable_statements_entered_change_is_still_the_next_change():
    facts, problems = registry_facts(registry(mp_c=UNAVAILABLE), SCORED)
    assert problems == []
    assert facts.set_index("doc_id").at["mp_b", "next_rate_change_bp"] == 0


def test_a_change_of_rate_type_across_an_unavailable_statement_is_found():
    rows = registry(mp_e={**UNAVAILABLE, **NO_FACTS})
    facts, problems = registry_facts(rows, [d for d in SCORED if d != "mp_e"])
    assert problems == []
    assert rate_type_changes(facts) == [("2069/70", "2071/72", "bank_rate", "repo_rate")]


def test_rate_type_changes_are_found_between_consecutive_years():
    facts, _ = registry_facts(registry(), SCORED)
    assert rate_type_changes(facts) == [("2070/71", "2071/72", "bank_rate", "repo_rate")]


# Correlations and leave-one-out


def test_correlate_gives_both_coefficients_on_finite_pairs():
    row = correlate([1.0, 2.0, 3.0, 4.0, math.nan], [2.0, 4.0, 5.0, 9.0, 1.0])
    assert row["n"] == 4
    assert row["spearman_rho"] == pytest.approx(1.0)
    assert row["pearson_r"] == pytest.approx(stats.pearsonr([1, 2, 3, 4], [2, 4, 5, 9])[0])
    assert 0 <= row["pearson_p_diagnostic"] <= 1


def test_correlate_needs_enough_varying_documents():
    assert "fewer than" in correlate([1.0, 2.0], [1.0, 2.0])["note"]
    flat = correlate([1.0, 2.0, 3.0], [5.0, 5.0, 5.0])
    assert math.isnan(flat["spearman_rho"]) and "the same" in flat["note"]


def test_leave_one_out_names_the_document_that_flips_a_sign():
    ids = ["a", "b", "c", "d", "e", "f"]
    x = [1.0, 2.0, 3.0, 4.0, 5.0, 6.0]
    y = [1.0, 2.0, 3.0, 4.0, 5.0, -40.0]  # f alone makes the correlation negative
    assert correlate(x, y)["pearson_r"] < 0
    rows = {row["dropped"]: row for row in leave_one_out(ids, x, y)}
    assert rows["f"]["pearson_r"] == pytest.approx(1.0)
    assert [d for d, row in rows.items() if row["pearson_sign_flip"]] == ["f"]
    assert all(row["n"] == 5 for row in rows.values())


def test_leave_one_out_skips_documents_without_a_value():
    rows = leave_one_out(["a", "b", "c", "d"], [1.0, 2.0, 3.0, 4.0], [1.0, math.nan, 2.0, 4.0])
    assert [row["dropped"] for row in rows] == ["a", "c", "d"]


def test_a_zero_correlation_has_no_sign_to_flip():
    ids, x = ["a", "b", "c", "d", "e"], [1.0, 2.0, 3.0, 4.0, 5.0]
    y = [2.0, 3.0, 4.0, 5.0, 1.0]  # Spearman's rho is exactly 0
    assert correlate(x, y)["spearman_rho"] == pytest.approx(0.0)
    assert not any(row["spearman_sign_flip"] for row in leave_one_out(ids, x, y))


# Associations, groups and labels


def test_primary_associations_overall_and_within_each_era():
    table, _ = associations(documents())
    primary = pick(table, target="policy_rate")
    assert set(primary["analysis"]) == {PRIMARY}
    assert set(primary["group"]) == {
        OVERALL,
        "bank_rate 2066/67 to 2070/71",
        "repo_rate 2071/72 to 2073/74",
    }
    overall = pick(primary, group=OVERALL, measure="hawkish_intensity").iloc[0]
    assert overall["pooled_rate_types"] and overall["n"] == 7
    bank = pick(primary, group="bank_rate 2066/67 to 2070/71", measure="hawkish_intensity")
    assert not bank["pooled_rate_types"].iloc[0] and bank["n"].iloc[0] == 4
    x = [6.5, 7.0, 8.0, 7.5]
    expected = stats.spearmanr(x, [2.0, 3.0, 5.0, 4.0])[0]
    assert bank["spearman_rho"].iloc[0] == pytest.approx(expected)
    net = pick(primary, group=OVERALL, measure="net_stance").iloc[0]
    assert net["secondary"] and net["n"] == 6  # undefined for mp_h


def test_exploratory_next_change_never_crosses_a_rate_type_within_an_era():
    table, loo = associations(documents())
    nxt = pick(table, target="next_rate_change_bp")
    assert set(nxt["analysis"]) == {EXPLORATORY}
    bank = pick(nxt, group="bank_rate 2066/67 to 2070/71", measure="hawkish_intensity").iloc[0]
    assert bank["n"] == 3 and not bank["pooled_rate_types"]  # mp_e's next crosses
    overall = pick(nxt, group=OVERALL, measure="hawkish_intensity").iloc[0]
    assert overall["n"] == 6 and overall["pooled_rate_types"]  # mp_h has no next
    dropped = pick(loo, target="next_rate_change_bp", group="bank_rate 2066/67 to 2070/71")
    assert "mp_e" not in set(dropped["dropped"])


def test_every_correlation_has_its_leave_one_out_rows():
    table, loo = associations(documents())
    for row in table.itertuples():
        mine = pick(loo, target=row.target, group=row.group, measure=row.measure)
        assert len(mine) == row.n
        if len(mine):
            # With 3 documents, leaving one out leaves too few: NaN on both sides.
            assert row.loo_spearman_min == pytest.approx(mine["spearman_rho"].min(), nan_ok=True)
            flipped = ";".join(mine.loc[mine["spearman_sign_flip"], "dropped"])
            assert row.spearman_sign_flipped_by == flipped


def test_every_p_value_is_named_diagnostic():
    table, _ = associations(documents())
    p_columns = [c for c in table.columns if c.endswith("_p") or "_p_" in c]
    assert p_columns and all(c.endswith("_p_diagnostic") for c in p_columns)


def test_direction_means_by_rate_decision():
    means = direction_means(documents())
    assert set(means["analysis"]) == {EXPLORATORY}
    hikes = pick(means, group=OVERALL, rate_direction="hike", measure="hawkish_intensity").iloc[0]
    assert hikes["n"] == 3 and hikes["mean"] == pytest.approx((3.0 + 5.0 + 2.5) / 3)
    assert hikes["doc_ids"] == "mp_b;mp_d;mp_g"
    holds = pick(means, group="repo_rate 2071/72 to 2073/74", rate_direction="hold")
    assert set(holds["n"]) == {0} and holds["mean"].isna().all()
    one = pick(means, group=OVERALL, rate_direction="hold", measure="hawkish_intensity").iloc[0]
    assert one["n"] == 1 and math.isnan(one["sd"])  # mp_c is not scored


def test_summary_labels_primary_exploratory_pooled_and_p_values():
    table, _ = associations(documents())
    text = summary_markdown(table, direction_means(documents()), ["context"], "fig.png")
    assert "## Primary (H1): stance and the policy rate level" in text
    assert text.count("Exploratory, not a test of H1") == 2
    assert text.count("| p (diagnostic) |") >= 2 and "diagnostic only" in text
    assert f"| {OVERALL} **pooled** |" in text
    assert "flipped by" in text and "`fig.png`" in text


# Gregorian fiscal years for the ticks and labels.
GREGORIAN = {fy: f"G{fy}" for _, fy, *_ in FACTS}


def test_figures_are_written(tmp_path):
    facts, _ = registry_facts(registry(), SCORED)
    path = tmp_path / "figures" / "h1.png"
    plot_timeline(facts, documents(), GREGORIAN, path)
    assert path.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
    table, _ = associations(documents())
    plot_scatter(documents(), table, GREGORIAN, tmp_path / "scatter.pdf")
    assert (tmp_path / "scatter.pdf").read_bytes()[:4] == b"%PDF"


def test_timeline_overlays_both_versions_and_covers_no_data_with_text():
    import matplotlib.pyplot as plt
    from matplotlib.colors import to_hex

    facts, _ = registry_facts(registry(), SCORED)
    figure = timeline_figure(facts, documents(), GREGORIAN)
    assert overlaps(figure) == []
    rate, hawkish, dovish, net = figure.axes[:4]
    titles = [axis.get_title(loc="left") for axis in (rate, hawkish, dovish, net)]
    assert [t[:3] for t in titles] == ["(a)", "(b)", "(c)", "(d)"]
    # All terms solid in the measure's hue, excluding rate terms dashed and lighter.
    lines = [line for line in hawkish.lines if len(line.get_xdata()) > 1]
    styles = {to_hex(line.get_color()): line.get_linestyle() for line in lines}
    # The thin era divider, then the two versions.
    assert styles == {ps.AXIS: "-", ps.HAWKISH: "-", ps.LIGHTER[ps.HAWKISH]: "--"}
    # Every statement here is held out: each marker is hollow.
    faces = {to_hex(line.get_markerfacecolor()) for line in hawkish.lines
             if len(line.get_xdata()) == 1}  # fmt: skip
    assert faces == {ps.SURFACE}
    # The era names, the era shapes and the Gregorian ticks.
    assert {t.get_text() for t in rate.texts} == {"Bank-rate era", "Repo-rate era"}
    shapes = {line.get_marker() for line in rate.lines if len(line.get_xdata()) == 1}
    assert shapes == {"o", "s"}
    assert net.get_xticklabels()[0].get_text() == "G2066/67\n2066/67"
    plt.close(figure)


def test_scatter_shows_the_tables_rho_and_names_only_the_extremes():
    import matplotlib.pyplot as plt

    table, _ = associations(documents())
    figure = scatter_figure(documents(), table, GREGORIAN)
    assert overlaps(figure) == []
    assert len(figure.axes) == 4
    for axis, measure in zip(figure.axes, ["hawkish_intensity", versioned("hawkish_intensity",
                             EXCLUDING), "dovish_intensity",
                             versioned("dovish_intensity", EXCLUDING)], strict=True):  # fmt: skip
        row = pick(table, target="policy_rate", group=OVERALL, measure=measure).iloc[0]
        texts = [t.get_text() for t in axis.texts]
        assert ps.rho_note(row.spearman_rho, row.n) in texts
        # The highest and lowest intensity, each named once.
        assert len(texts) == 3
    named = {t.get_text() for t in figure.axes[0].texts[1:]}
    assert named == {GREGORIAN["2069/70"], GREGORIAN["2073/74"]}  # mp_d highest, mp_h lowest
    plt.close(figure)


# The script, end to end, on a temporary project.


def load_script():
    path = Path(__file__).parent.parent / "scripts" / "10_h1.py"
    spec = importlib.util.spec_from_file_location("h1_script", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def make_project(root: Path, frozen: bool = True, scores: bool = True, **blank) -> Path:
    (root / "config").mkdir()
    lexicon = {
        "rules": [{"id": "R4", "window_tokens": 12}],
        "frozen": frozen,
        "terms": TERMS,
    }
    (root / "lexicon.yaml").write_text(yaml.safe_dump(lexicon), encoding="utf-8")
    values = {
        "scoring_scope": "body",
        "registry": {"path": "registry.csv"},
        "stance": {"lexicon": "lexicon.yaml", "scores": "processed/stance_scores.csv", **SETTINGS},
        "h1": {
            "associations": "reports/h1_associations.csv",
            "leave_one_out": "reports/h1_leave_one_out.csv",
            "direction_means": "reports/h1_direction_means.csv",
            "summary": "reports/h1_summary.md",
            "figure": "reports/figures/h1.png",
        },
    }
    config = root / "config" / "config.yaml"
    config.write_text(yaml.safe_dump(values), encoding="utf-8")
    write_registry(registry(**blank), root / "registry.csv")
    if scores:
        digest = load_lexicon(root / "lexicon.yaml", SETTINGS).digest
        frame = documents()[["doc_id", "split", *MEASURES]].assign(lexicon_sha256=digest)
        (root / "processed").mkdir()
        frame.to_csv(root / "processed" / "stance_scores.csv", index=False)
    return config


def run(monkeypatch, config: Path, script=None) -> int:
    monkeypatch.setattr(sys, "argv", ["10_h1.py", "--config", str(config)])
    return (script or load_script()).main()


def test_script_refuses_an_unfrozen_lexicon_before_reading_rates(tmp_path, monkeypatch, capsys):
    config = make_project(tmp_path, frozen=False)
    script = load_script()

    def refuse(path):
        raise AssertionError("the registry was read before the lexicon was checked")

    monkeypatch.setattr(script, "read_registry", refuse)
    assert run(monkeypatch, config, script) == 1
    assert "frozen: true" in capsys.readouterr().err


def test_script_needs_scores_from_the_stance_script(tmp_path, monkeypatch, capsys):
    config = make_project(tmp_path, scores=False)
    assert run(monkeypatch, config) == 1
    assert "run scripts/09_stance_oos.py first" in capsys.readouterr().err


def test_script_refuses_scores_from_another_lexicon(tmp_path, monkeypatch, capsys):
    config = make_project(tmp_path)
    path = tmp_path / "processed" / "stance_scores.csv"
    frame = pd.read_csv(path)
    frame.loc[0, "lexicon_sha256"] = "0123456789ab"
    frame.to_csv(path, index=False)
    assert run(monkeypatch, config) == 1
    assert "mp_a" in capsys.readouterr().err
    assert not (tmp_path / "reports").exists()


def test_script_writes_nothing_while_rates_are_blank(tmp_path, monkeypatch, capsys):
    config = make_project(tmp_path, mp_c={"rate_change_bp": ""}, mp_d={"policy_rate": ""})
    assert run(monkeypatch, config) == 1
    err = capsys.readouterr().err
    assert "mp_c: rate_change_bp is blank" in err and "mp_d: policy_rate is blank" in err
    assert not (tmp_path / "reports").exists()


def test_script_writes_every_output(tmp_path, monkeypatch, capsys):
    config = make_project(tmp_path)
    assert run(monkeypatch, config) == 0
    reports = tmp_path / "reports"
    table = pd.read_csv(reports / "h1_associations.csv")
    assert set(table["analysis"]) == {PRIMARY, EXPLORATORY}
    assert set(table["version"]) == set(VERSIONS)
    means = pd.read_csv(reports / "h1_direction_means.csv")
    assert set(means["version"]) == set(VERSIONS)
    assert (reports / "h1_leave_one_out.csv").is_file()
    assert (reports / "h1_direction_means.csv").is_file()
    summary = (reports / "h1_summary.md").read_text(encoding="utf-8")
    assert "bank_rate to repo_rate between 2070/71 and 2071/72" in summary
    assert "not scored: mp_c" in summary
    # One figure, both versions overlaid.
    assert [p.name for p in (reports / "figures").iterdir()] == ["h1.png"]
    assert "hawkish_intensity_excluding_rate_terms" in summary
    assert "wrote" in capsys.readouterr().out
