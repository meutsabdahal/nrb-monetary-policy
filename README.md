# A Longitudinal Natural Language Processing Analysis of Nepal Rastra Bank Monetary Policy Documents to Quantify Policy Stance and Epistemic Uncertainty

**Author:** Utsab Dahal · MSc thesis, 2026

This repository measures two constructs in the 17 annual English monetary policy statements
of Nepal Rastra Bank (NRB), FY 2066/67 to 2082/83 (2009/10 to 2025/26):

- **Policy stance:** hawkish against dovish, measured with a rule-governed lexicon as
  hawkish and dovish intensity per 100 prose segments.
- **Epistemic uncertainty:** the share of words on the Loughran-McDonald Uncertainty
  list.

FinBERT is run for comparison only. It is a measurement study, not a forecasting one. The
lexicon was derived blind to rates on seven development statements, then frozen and tested
once on nine held-out statements. Every result is reported in the primary scope (the
statement body) and checked against the whole document. Neither construct is treated as
sentiment or tone.

## Research questions and hypotheses

- **H1 (primary):** text-measured stance relates to the level of the policy rate. Its
  relation to the direction of the next policy move is exploratory only.
- **H2:** epistemic uncertainty is higher in shock periods (the 2015 earthquake; COVID-19,
  2020/21). The effect size is Cohen's d.

Every p-value is diagnostic, not a test: the statements are a short yearly series.

## Key findings

- **H1 is not supported, and the correlations are not robust.**
  - **The level relation:** Spearman's rho with the policy rate level is 0.39 for hawkish
    intensity and -0.17 for dovish intensity, over 16 statements with a fixed rate. No
    diagnostic p-value is below 0.05, pooled or within either rate era
    ([table](reports/tables/table_h1_primary.csv),
    [figure](reports/figures/fig_stance_policy_rate.png)).
  - **The sign is unstable.** It reverses with the document scope, with a shorter
    direction window, and with single direction words dropped
    ([table](reports/tables/table_robustness.csv),
    [figure](reports/figures/fig_robustness.png)).
  - **The held-out test** has a within-era prediction for one statement only
    ([summary](reports/stance_oos_heldout.md)).
- **H2 is not supported.**
  - **The contrast:** shock statements carry less LM uncertainty than stable ones:
    d = -0.73, 95% bootstrap interval -1.96 to -0.01, with 3 shock and 14 stable statements
    ([table](reports/tables/table_h2.csv),
    [figure](reports/figures/fig_uncertainty_shocks.png)).
  - **The same sign holds** in the document scope and without the risk words, where
    both intervals include zero ([variant](reports/h2_excluding_risk.md)).
  - **A confound (exploratory):** the contrast is confounded with a downward trend in
    uncertainty, rho -0.46 with the fiscal year. Against their two neighbours on each
    side, the shock statements show no consistent rise
    ([exploratory](reports/h2_exploratory.md)).
- **Agreement between instruments.**
  - **FinBERT and LM:** FinBERT's neutral share falls as LM uncertainty rises, rho -0.77
    over 17 statements.
  - **FinBERT and net stance:** FinBERT's document score barely tracks net stance: rho
    -0.28 with all terms, -0.01 without the rate terms
    ([table](reports/tables/table_agreement.csv),
    [figure](reports/figures/fig_agreement.png)).

## Method in brief

1. **Registry:** one row per statement, with policy facts entered by hand from NRB sources and validated.
2. **Extraction:** English text from the PDFs with pdfplumber; sideways pages are flagged.
3. **Segmentation:** sentences, prose against debris, and sections from the statements' own headings.
4. **Body scope:** prose in the numbered paragraphs of the statement body is the primary scope; every prose segment is the check.
5. **LM uncertainty:** the Uncertainty word share, with no stopword removal and positive dictionary years only; "may" the month counts in no list.
6. **Stance lexicon:**
   - **Derivation:** rules R1 to R6, applied to seven development statements, with no rate data read.
   - **Audit:** an audit of judged hits.
   - **Freeze:** sha256 `40b1dd07b762`, tag `lexicon-v1-frozen`.
   - **Two versions:** every figure is reported with all terms and excluding the rate terms.
7. **FinBERT:** ProsusAI/finbert at a pinned revision, inference only, as a comparison instrument.
8. **Held-out test:** nine held-out statements are scored once with the frozen lexicon, against fits on the development set.
9. **Analyses:** H1 (Spearman and Pearson, leave-one-out), H2 (Cohen's d, seeded bootstrap, leave-one-out), and agreement between instruments.
10. **Sensitivity:** the direction window (8, 12, 16 tokens), each term dropped, the document scope, and H2 without RISK, RISKS and RISKY.

Details, configuration keys and the guards each step enforces are in
[docs/methods.md](docs/methods.md).

## Reproducibility

- **Requirements:**
  - [uv](https://docs.astral.sh/uv/) and Python 3.11 or later (verified with 3.14);
  - a CPU (PyTorch is installed CPU-only);
  - internet access for the first `uv sync`, and for FinBERT's one-time download at its
    pinned revision.
- **Data you must supply:**
  - the 17 English statement PDFs in `data/raw/en/`, named as `registry.pdf_name` in
    [config/config.yaml](config/config.yaml);
  - the licensed Loughran-McDonald Master Dictionary CSV in `data/lexicons/`.
- **Run:**

  ```
  uv sync --locked --all-groups
  make all PY="uv run --locked python"
  ```

- **Runtime:** about 21 minutes on one laptop CPU.
- **Verified on 2026-10-20.** From a fresh clone with an environment built only from
  `uv.lock`, every CSV, LaTeX table, PNG and PDF that `make all` writes came out byte
  for byte as committed. The Markdown summaries differ only in their timestamp line
  ([log](notes/experiments/2026-10-20_clean-rerun.md)). This was checked on one machine
  only.

## Human decision points

The pipeline stops at these points by design, and runs on only once a person's decision
is recorded in a tracked file. All are recorded.

| decision | recorded in | status |
|---|---|---|
| Policy facts entered from NRB sources, and every statement's PDF present | `data/registry/corpus_registry.csv` | recorded 2026-10-19 |
| Stance lexicon derived, audited and frozen | `frozen: true` in `data/stance_lexicon/hawkish_dovish.yaml` | recorded 2026-10-19 |
| Shock statements listed, and their release dates confirmed | `periods.shock`, `periods.confirmed` in config | listed 2026-10-18, confirmed 2026-10-19 |
| Variant lexicons allowed to rescore held-out statements | `sensitivity.allow_held_out_variants` in config | decided 2026-10-18, set 2026-10-20 |
| Each sampled "may" judged month or modal | `reports/lm_may_check.csv` | recorded 2026-10-19 |
| Each R6 audit row judged | `reports/r6_worksheet.csv` | recorded 2026-10-19 |

The reasoning behind each decision is in [docs/decisions.md](docs/decisions.md).

## Outputs

`scripts/15_thesis_outputs.py` builds every thesis figure and table, in
`reports/figures/` (PNG at 300 dpi, in one shared style, `src/nrbnlp/plotstyle.py`)
and `reports/tables/` (CSV and LaTeX). It reads only what the scripts below wrote.

| output | from |
|---|---|
| `fig_stance_policy_rate`, `fig_h1_scatter`, `table_h1_primary`, `table_h1_exploratory`, `table_h1_direction_means` | `10_h1.py` (stance scores from `09_stance_oos.py`) |
| `table_stance_oos`, `table_corpus` | `09_stance_oos.py`, `06_score_lm.py` |
| `fig_uncertainty_shocks`, `table_h2` | `11_h2.py` (LM scores from `06_score_lm.py`) |
| `fig_agreement`, `table_agreement` | `12_agreement.py` |
| `fig_robustness`, `table_robustness` | `14_sensitivity.py` |
| `fig_rq2_funnel` | `09c_rq2_funnel.py` (saved segments and stance scores) |

## Limitations

The stated limitations include the small, dependent sample, the two rate instruments
(bank rate, then repo rate) and the sparse lexicon hits; see
[notes/limitations.md](notes/limitations.md).

## Repository layout

```
config/       config.yaml, the single source of paths, splits and thresholds
data/         registry, stance lexicon, baselines (tracked); raw, lexicons, interim, processed (local)
docs/         methods and decisions
notes/        experiment logs and stated limitations
reports/      reports, tables/ and figures/
scripts/      pipeline steps 01 to 15
src/nrbnlp/   the Python package
tests/        unit tests on synthetic data
```

## How to cite

Dahal, U. (2026). *A Longitudinal Natural Language Processing Analysis of Nepal Rastra
Bank Monetary Policy Documents to Quantify Policy Stance and Epistemic Uncertainty*. MSc
thesis code and data. https://github.com/meutsabdahal/nrb-monetary-policy

```bibtex
@misc{dahal2026nrb,
  author       = {Dahal, Utsab},
  title        = {A Longitudinal Natural Language Processing Analysis of Nepal Rastra
                  Bank Monetary Policy Documents to Quantify Policy Stance and
                  Epistemic Uncertainty},
  year         = {2026},
  note         = {MSc thesis code and data},
  howpublished = {\url{https://github.com/meutsabdahal/nrb-monetary-policy}}
}
```

## Licence

MIT; see [LICENSE](LICENSE). The NRB statement PDFs and the Loughran-McDonald dictionary
are not part of this repository, and their own terms apply.
