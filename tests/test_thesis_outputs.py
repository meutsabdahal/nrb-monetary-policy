"""Tests for the thesis outputs: the LaTeX writer, the robustness table and figure, figure
saving and the script, on a synthetic project whose inputs come from the real upstream
code."""

import importlib.util
import math
import sys
from pathlib import Path

import pandas as pd
import pytest
import yaml

from nrbnlp import agreement as agreement_module
from nrbnlp import plotstyle as ps
from nrbnlp.funnel import STAGES, with_total
from nrbnlp.h1 import associations, direction_means, registry_facts
from nrbnlp.h2 import comparisons
from nrbnlp.registry import write_registry
from nrbnlp.sensitivity import (
    SCOPE_LABEL,
    baseline,
    drop_variants,
    primary,
    scope_rows,
    score_documents,
    window_variants,
    with_changes,
)
from nrbnlp.stance import VERSIONS, document_scores, load_lexicon
from nrbnlp.stance_oos import MEASURES, oos_table
from nrbnlp.thesis_outputs import (
    latex_escape,
    latex_table,
    plot_robustness,
    read_report,
    robustness_figure,
    robustness_table,
    robustness_variants,
    save_figure,
    variant_name,
    write_table,
)
from test_sensitivity import VALUES, registry_rows, segments
from test_stance import SETTINGS

PNG, PDF = b"\x89PNG\r\n\x1a\n", b"%PDF"


def test_latex_escapes_special_characters():
    assert latex_escape("a_b & 5% #1 {x} $y ~ ^") == (
        r"a\_b \& 5\% \#1 \{x\} \$y \textasciitilde{} \textasciicircum{}"
    )
    assert latex_escape("back\\slash") == r"back\textbackslash{}slash"


def test_latex_table_is_booktabs_with_formatted_cells():
    frame = pd.DataFrame({"measure": ["net_stance"], "rho": [0.12345], "p": [math.nan],
                          "pooled": [True]})  # fmt: skip
    text = latex_table(frame, "H1 (p diagnostic)", "tab:h1")
    assert r"\begin{tabular}{llll}" in text and r"\toprule" in text and r"\bottomrule" in text
    assert r"\label{tab:h1}" in text and r"\caption{H1 (p diagnostic)}" in text
    assert r"net\_stance & 0.123 & -- & yes \\" in text


def test_write_table_writes_csv_and_latex(tmp_path):
    paths = write_table(pd.DataFrame({"a": [1.0]}), "table_x", "Caption", tmp_path / "tables")
    assert [p.name for p in paths] == ["table_x.csv", "table_x.tex"]
    assert all(p.is_file() for p in paths)


def test_save_figure_writes_a_png_only(tmp_path):
    import matplotlib.pyplot as plt

    def plot(path):
        figure, axis = plt.subplots()
        axis.plot([1, 2], [1, 2])
        figure.savefig(path)
        plt.close(figure)

    paths = save_figure(plot, "fig_x", tmp_path)
    assert [p.name for p in paths] == ["fig_x.png"]
    assert paths[0].read_bytes()[:8] == PNG


def sensitivity_table(lexicon, facts) -> pd.DataFrame:
    segs = segments()
    base_rows = primary(score_documents(segs, lexicon), facts)
    b = baseline(lexicon)
    tables = [with_changes(base_rows, base_rows).assign(label=b.label, kind=b.kind, detail="")]
    for v in [*window_variants(lexicon, [8, 12, 16]), *drop_variants(lexicon)]:
        rows = primary(score_documents(segs, v.lexicon), facts)
        tables.append(with_changes(rows, base_rows).assign(label=v.label, kind=v.kind,
                                                           detail=v.detail))  # fmt: skip
    return pd.concat(tables, ignore_index=True)


def test_robustness_table_puts_the_document_scope_after_the_frozen_lexicon(tmp_path):
    lexicon = load_lexicon_values(tmp_path)
    facts, _ = registry_facts(registry_rows(), list(segments()))
    sensitivity = sensitivity_table(lexicon, facts)
    scores = score_documents(segments(), lexicon)
    scope = scope_rows(scores, facts, primary(scores, facts), "document")
    table = robustness_table(pd.concat([sensitivity, scope], ignore_index=True), 2, VERSIONS[0])
    assert list(table["variant"][:3]) == ["frozen lexicon", SCOPE_LABEL, "window 8"]
    assert len(table) == 7


def test_robustness_table_has_the_summary_rows(tmp_path):
    lexicon = load_lexicon_values(tmp_path)
    facts, _ = registry_facts(registry_rows(), list(segments()))
    sensitivity = sensitivity_table(lexicon, facts)
    table = robustness_table(sensitivity, 2, VERSIONS[0])
    # Each version has its own table in the same layout: measures named without suffix.
    excluding = robustness_table(sensitivity, 2, VERSIONS[1])
    assert list(excluding.columns) == list(table.columns)
    assert list(excluding["variant"]) == list(table["variant"])
    assert not any("excluding" in column for column in table.columns)
    assert list(table["variant"][:4]) == [
        "frozen lexicon", "window 8", "window 12 (frozen)", "window 16",
    ]  # fmt: skip
    assert len(table) == 6
    assert "all_documents (pooled): hawkish_intensity rho" in table.columns
    assert "all_documents (pooled): hawkish_intensity change" in table.columns
    assert list(table["variant"]) == robustness_variants(sensitivity, 2)


def test_robustness_figure_has_a_panel_per_measure_and_group_and_both_versions(tmp_path):
    import matplotlib.pyplot as plt

    from nrbnlp.figures import overlaps

    lexicon = load_lexicon_values(tmp_path)
    facts, _ = registry_facts(registry_rows(), list(segments()))
    sensitivity = sensitivity_table(lexicon, facts)
    figure = robustness_figure(sensitivity, 2)
    groups = sensitivity["group"].nunique()
    assert len(figure.axes) == 3 * groups
    assert overlaps(figure) == []
    first = figure.axes[0]
    variants = robustness_variants(sensitivity, 2)
    assert [t.get_text() for t in first.get_yticklabels()] == [variant_name(v) for v in variants]
    # Two dots a row: all terms filled in the measure's colour, excluding rate terms
    # hollow in its lighter tint (the colour of a hollow dot is its edge).
    colours = set()
    for dot in first.collections:
        face, edge = dot.get_facecolors()[0][:3].round(3), dot.get_edgecolors()[0][:3].round(3)
        colours.add(tuple(edge if tuple(face) == (1.0, 1.0, 1.0) else face))
    expected = {ps.HAWKISH, ps.LIGHTER[ps.HAWKISH]}
    assert colours == {
        tuple(round(v, 3) for v in plt.matplotlib.colors.to_rgb(c)) for c in expected
    }
    plt.close(figure)
    plot_robustness(sensitivity, 2, tmp_path / "robustness.png")
    assert (tmp_path / "robustness.png").read_bytes()[:8] == PNG


def test_variant_names_are_plain_words():
    assert variant_name("without increase (direction)") == "Without \u201cincrease\u201d"
    assert variant_name("without reverse repo (one_way)") == "Without \u201creverse repo\u201d"
    assert variant_name("window 12 (frozen)") == "Window 12 (frozen)"
    assert variant_name("frozen lexicon") == "Frozen lexicon"


def test_agreement_labels_cover_no_point_even_when_crowded():
    import matplotlib.pyplot as plt

    from nrbnlp.agreement import agreement_figure
    from nrbnlp.figures import overlaps

    long_b = "net_stance_excluding_rate_terms"
    correlations = pd.DataFrame(
        {"comparison": ["one", "two"], "instrument_a": ["finbert_neutral_share"] * 2,
         "instrument_b": ["lm_uncertainty", long_b], "spearman_rho": [-0.77, 0.1],
         "n": [12, 12]}
    )  # fmt: skip
    xs = [0.45, 0.452, 0.455, 0.5, 0.52, 0.53, 0.55, 0.6, 0.65, 0.7, 0.72, 0.73]
    ys = [0.0060, 0.0061, 0.0059, 0.005, 0.0052, 0.0041, 0.0042, 0.004, 0.0033, 0.002, 0.0011,
          0.0012]  # fmt: skip
    rows = []
    for comparison, b in (("one", "lm_uncertainty"), ("two", long_b)):
        for i, (x, y) in enumerate(zip(xs, ys, strict=True)):
            rows.append({"comparison": comparison, "doc_id": f"mp_20{66 + i}_{67 + i}",
                         "finbert_neutral_share": x, b: y, "top": i in (1, 5, 10)})  # fmt: skip
    calendar = pd.DataFrame(
        {"doc_id": [f"mp_20{66 + i}_{67 + i}" for i in range(12)],
         "fy_bs": [f"20{66 + i}/{67 + i}" for i in range(12)],
         "fy_gregorian": [f"20{9 + i:02d}/{10 + i:02d}" for i in range(12)],
         "rate_type": ["bank_rate"] * 7 + ["repo_rate"] * 5}
    )  # fmt: skip
    figure = agreement_figure(pd.DataFrame(rows), correlations, calendar)
    assert overlaps(figure) == []
    # The top gaps are named by their Gregorian fiscal year.
    named = {t.get_text() for t in figure.axes[0].texts}
    assert {"2010/11", "2014/15", "2019/20"} <= named
    plt.close(figure)


def load_lexicon_values(root: Path):
    path = root / "lexicon.yaml"
    path.write_text(yaml.safe_dump(VALUES, allow_unicode=True), encoding="utf-8")
    return load_lexicon(path, SETTINGS)


# The script, end to end, on a temporary project.


def load_script():
    path = Path(__file__).parent.parent / "scripts" / "15_thesis_outputs.py"
    spec = importlib.util.spec_from_file_location("thesis_script", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


SHOCKS = {"quake": ["mp_c"], "virus": ["mp_e"]}


def make_project(root: Path, confirmed: bool = True, with_mt: bool = False) -> Path:
    for folder in ("config", "processed", "reports"):
        (root / folder).mkdir()
    lexicon = load_lexicon_values(root)
    rows = registry_rows()
    for row in rows:
        row["release_date"] = "2030-07-15"
    write_registry(rows, root / "registry.csv")
    facts, problems = registry_facts(rows, list(segments()))
    assert problems == []
    stance = pd.DataFrame(
        [{"doc_id": d, "fy_bs": facts.set_index("doc_id").at[d, "fy_bs"], "fy_gregorian": "x",
          "split": "lexicon_test" if i > 2 else "lexicon_dev", **document_scores(s, lexicon)}
         for i, (d, s) in enumerate(segments().items())]
    )  # fmt: skip
    stance.to_csv(root / "processed" / "stance_scores.csv", index=False)
    documents = stance[["doc_id", "split", *MEASURES]].merge(facts, on="doc_id")
    oos_table(documents).to_csv(root / "reports" / "stance_oos.csv", index=False)
    table, _ = associations(documents.sort_values("fy_bs").reset_index(drop=True))
    table.to_csv(root / "reports" / "h1_associations.csv", index=False)
    direction_means(documents).to_csv(root / "reports" / "h1_direction_means.csv", index=False)
    lm = facts[["doc_id", "fy_bs"]].assign(
        fy_gregorian="x",
        total_words=[1000, 1100, 1200, 900, 950, 1050],
        uncertainty_prop=[0.004, 0.005, 0.009, 0.0045, 0.008, 0.0042],
        modal_confidence=[0.90, 0.88, 0.80, 0.91, 0.82, 0.89],
    )
    lm.to_csv(root / "processed" / "lm_scores.csv", index=False)
    bootstrap = {"bootstrap_seed": 1, "bootstrap_draws": 200, "interval": 0.95}
    roles = {"uncertainty_prop": "tested", "modal_confidence": "descriptive"}
    effects, _ = comparisons(lm, SHOCKS, bootstrap, roles)
    effects.to_csv(root / "reports" / "h2_effects.csv", index=False)
    frame = (
        stance[["doc_id", "net_stance", "net_stance_excluding_rate_terms"]]
        .merge(lm, on="doc_id")
        .assign(
            finbert_score=[0.1, 0.2, 0.05, 0.3, 0.15, 0.12],
            finbert_neutral_share=[0.6, 0.7, 0.5, 0.65, 0.55, 0.62],
            lm_uncertainty=lm["uncertainty_prop"],
        )
    )
    correlations, docs = [], []
    for name, (a, b) in agreement_module.COMPARISONS.items():
        row, table = agreement_module.agreement(frame, a, b, top=2)
        version = agreement_module.comparison_version(name)
        correlations.append(
            {"comparison": name, "version": version, "instrument_a": a, "instrument_b": b, **row}
        )
        docs.append(table.assign(comparison=name, version=version))
    pd.DataFrame(correlations).to_csv(root / "reports" / "agreement.csv", index=False)
    pd.concat(docs).to_csv(root / "reports" / "agreement_documents.csv", index=False)
    sensitivity_table(lexicon, facts).to_csv(root / "reports" / "sensitivity.csv", index=False)
    counts = [[400, 120, 80, 30, 3, 2]] * len(stance)
    funnel = pd.DataFrame(counts, columns=list(STAGES)).assign(doc_id=list(stance["doc_id"]))
    with_total(funnel).to_csv(root / "reports" / "rq2_funnel.csv", index=False)
    if with_mt:
        pd.DataFrame([{"measure": "net_stance", "n": 6, "mean_abs_diff": 0.1}]).to_csv(
            root / "reports" / "mt_check.csv", index=False
        )
    values = {
        "scoring_scope": "body",
        "registry": {"path": "registry.csv"},
        "stance": {
            "lexicon": "lexicon.yaml",
            "scores": "processed/stance_scores.csv",
            "oos_report": "reports/stance_oos.csv",
            "funnel": "reports/rq2_funnel.csv",
            **SETTINGS,
        },  # fmt: skip
        "h1": {
            "associations": "reports/h1_associations.csv",
            "direction_means": "reports/h1_direction_means.csv",
        },  # fmt: skip
        "lm": {"path": "processed/lm_scores.csv"},
        "periods": {"shock": SHOCKS, "confirmed": confirmed},
        "h2": {"effects": "reports/h2_effects.csv"},
        "agreement": {
            "correlations": "reports/agreement.csv",
            "documents": "reports/agreement_documents.csv",
        },  # fmt: skip
        "sensitivity": {"table": "reports/sensitivity.csv", "top_drops": 5},
        "mt": {"report": "reports/mt_check.csv"},
        "thesis": {
            "figures_dir": "reports/figures",
            "tables_dir": "reports/tables",
            "figures": {
                "stance_rate": "fig_stance",
                "uncertainty": "fig_uncertainty",
                "agreement": "fig_agreement",
                "robustness": "fig_robustness",
                "h1_scatter": "fig_h1_scatter",
                "funnel": "fig_funnel",
            },  # fmt: skip
            "tables": {
                k: f"table_{k}"
                for k in (
                    "corpus",
                    "stance_oos",
                    "h1_primary",
                    "h1_exploratory",
                    "h1_direction_means",
                    "h2",
                    "agreement",
                    "robustness",
                    "mt_check",
                )
            },  # fmt: skip
        },
    }
    config = root / "config" / "config.yaml"
    config.write_text(yaml.safe_dump(values), encoding="utf-8")
    return config


def run(monkeypatch, config: Path) -> int:
    monkeypatch.setattr(sys, "argv", ["15_thesis_outputs.py", "--config", str(config)])
    return load_script().main()


def test_script_builds_every_figure_and_table(tmp_path, monkeypatch, capsys):
    config = make_project(tmp_path)
    assert run(monkeypatch, config) == 0
    figures = tmp_path / "reports" / "figures"
    # One figure each, every stance figure holding both versions.
    stems = ["fig_stance", "fig_h1_scatter", "fig_uncertainty", "fig_agreement",
             "fig_robustness", "fig_funnel"]  # fmt: skip
    for stem in stems:
        assert (figures / f"{stem}.png").read_bytes()[:8] == PNG
    assert sorted(p.name for p in figures.iterdir()) == sorted(f"{s}.png" for s in stems)
    tables = tmp_path / "reports" / "tables"
    for stem in ("corpus", "stance_oos", "h1_primary", "h1_exploratory", "h1_direction_means",
                 "h2", "agreement", "robustness"):  # fmt: skip
        assert (tables / f"table_{stem}.csv").is_file()
        assert r"\begin{tabular}" in (tables / f"table_{stem}.tex").read_text(encoding="utf-8")
    h2 = pd.read_csv(tables / "table_h2.csv")
    assert set(h2.loc[h2["measure"] == "modal_confidence", "role"]) == {"descriptive"}
    assert not (tables / "table_mt_check.csv").exists()
    assert "no translation check" in capsys.readouterr().out
    corpus = pd.read_csv(tables / "table_corpus.csv")
    assert list(corpus["doc_id"]) == list(segments())
    primary_rows = pd.read_csv(tables / "table_h1_primary.csv")
    assert "spearman_p_diagnostic" in primary_rows.columns
    # Every stance table carries both versions, labelled.
    for stem in ("stance_oos", "h1_primary", "h1_exploratory", "h1_direction_means",
                 "robustness"):  # fmt: skip
        assert set(pd.read_csv(tables / f"table_{stem}.csv")["version"]) == set(VERSIONS)
    agreement = pd.read_csv(tables / "table_agreement.csv")
    assert set(agreement["version"].dropna()) == set(VERSIONS)
    # A table copied whole from a report holds the report's values exactly.
    source = (tmp_path / "reports" / "agreement.csv").read_text(encoding="utf-8")
    assert (tables / "table_agreement.csv").read_text(encoding="utf-8") == source


def test_reports_are_read_with_every_float_exact(tmp_path):
    path = tmp_path / "report.csv"
    path.write_text("x\n0.08650702358424028\n", encoding="utf-8")
    assert pd.read_csv(path)["x"][0] != 0.08650702358424028  # the default parser drifts
    assert read_report(path)["x"][0] == 0.08650702358424028


def test_script_adds_the_translation_check_when_it_has_run(tmp_path, monkeypatch):
    config = make_project(tmp_path, with_mt=True)
    assert run(monkeypatch, config) == 0
    assert (tmp_path / "reports" / "tables" / "table_mt_check.tex").is_file()


@pytest.mark.parametrize(
    "missing", ["reports/h2_effects.csv", "reports/sensitivity.csv", "reports/rq2_funnel.csv"]
)
def test_script_writes_nothing_without_every_input(tmp_path, monkeypatch, capsys, missing):
    config = make_project(tmp_path)
    (tmp_path / missing).unlink()
    assert run(monkeypatch, config) == 1
    assert f"{missing} not found" in capsys.readouterr().err
    assert not (tmp_path / "reports" / "figures").exists()
    assert not (tmp_path / "reports" / "tables").exists()


def test_script_needs_confirmed_shock_periods(tmp_path, monkeypatch, capsys):
    config = make_project(tmp_path, confirmed=False)
    assert run(monkeypatch, config) == 1
    assert "periods.confirmed is not true" in capsys.readouterr().err
    assert not (tmp_path / "reports" / "figures").exists()


def test_script_needs_a_frozen_lexicon(tmp_path, monkeypatch, capsys):
    config = make_project(tmp_path)
    path = tmp_path / "lexicon.yaml"
    values = yaml.safe_load(path.read_text(encoding="utf-8"))
    values["frozen"] = False
    path.write_text(yaml.safe_dump(values, allow_unicode=True), encoding="utf-8")
    assert run(monkeypatch, config) == 1
    assert "is not frozen" in capsys.readouterr().err
