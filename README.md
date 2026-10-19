# NRB monetary policy statements: stance and epistemic uncertainty

Code for the MSc thesis "A Longitudinal Natural Language Processing Analysis of Nepal
Rastra Bank Monetary Policy Documents to Quantify Policy Stance and Epistemic
Uncertainty".

## Purpose

This is a measurement study, not a forecasting one. It builds and checks two text
measures over NRB's annual English monetary policy statements, FY 2066/67 to 2082/83
(2009/10 to 2025/26):

- **Policy stance (hawkish against dovish).** A rule-governed lexicon gives hawkish and
  dovish intensity, each per 100 prose segments, reported separately. Net stance is a
  secondary figure. The inclusion rules, the scoring spec and the terms are in
  `data/stance_lexicon/hawkish_dovish.yaml`.
- **Epistemic uncertainty.** The Loughran-McDonald Uncertainty word list gives the share
  of prose words, with no stopword removal. A word counts only when its dictionary year
  is positive, and "may" the month counts in no list (`lm` in config). Modal confidence
  is reported, as a descriptive figure only.

Neither measure is sentiment or tone. FinBERT (ProsusAI/finbert, inference only) is a
comparison instrument, never ground truth. IndicTrans2 translation of the Nepali
originals is an optional robustness check, never an input to the main results.

- **H1 (primary):** text-measured stance relates to the level of the policy rate. Its
  relation to the next rate change is exploratory only.
- **H2:** uncertainty is higher in shock statements. The effect size is Cohen's d.

Every p-value in the outputs is labelled diagnostic.

## Data you must supply

None of these are in the repository.

| what | where | notes |
|---|---|---|
| English statement PDFs | `data/raw/en/` | Named as `registry.pdf_name` in `config/config.yaml`: `Monetary Policy for {ad} ({bs}).pdf`, for example `Monetary Policy for 10-11 (67-68).pdf` for FY 2067/68. |
| Nepali statement PDFs | `data/raw/ne/` | Same names. Needed only for the translation check (`13_mt_check.py`). |
| Loughran-McDonald Master Dictionary | `data/lexicons/Loughran-McDonald_MasterDictionary_1993-2025.csv` | Licensed; download it from the authors. The path is `lm.dictionary` in config. |
| Policy facts in the registry | `data/registry/corpus_registry.csv` | Release date, governor, policy rate, rate type, rate change, direction and source for each statement, entered by hand from NRB sources. See `data/registry/README.md`. |

Models are downloaded on first use from Hugging Face, at the revisions pinned in config:

- **FinBERT:** `finbert.revision`.
- **IndicTrans2 distilled:** `mt.revision`. Only the translation check uses it. The repository is gated, so it needs a Hugging Face account with access, logged in on the machine. It runs the model's own code (`trust_remote_code`).

## Decisions the pipeline waits for

Several steps refuse to run until a person has made a decision and recorded it in a
tracked file. This is deliberate.

| decision | where it is recorded | blocks |
|---|---|---|
| Policy facts entered and every PDF present, or the statement marked unavailable with a reason (`pdf_status`, `pdf_status_reason`) | registry; `01b_validate_registry.py` must pass | everything after step 1 |
| Lexicon terms derived, audited and frozen | `frozen: true` in the lexicon file | 09 to 15 |
| Shock statements listed and their release dates confirmed | `periods.shock`, `periods.confirmed` | 11, 15 |
| Variant lexicons allowed to rescore held-out statements | `sensitivity.allow_held_out_variants` | 14, 15 |
| Nepali text available as Unicode Devanagari | the Nepali PDFs (now set in the legacy Preeti font) | 13 (`make mt-check`), which is dropped from the thesis |
| Each sampled "may" judged month or modal | `judgement` column of `reports/lm_may_check.csv` | 06b's precision and recall (`make may-check`) |
| Each R6 worksheet row judged (`monetary`, and `hold_correct` for held rows) | `reports/r6_worksheet.csv` | 07c's purity (`make r6-purity`) |

The split into lexicon_dev and lexicon_test was drawn once and is never edited.
Held-out statements are scored once, with the frozen lexicon.

## How to run

```
make install   # uv, all dependency groups, CPU-only torch
make test      # unit tests, all on synthetic data
make lint      # ruff check and format check
make all       # every pipeline script in order, except 06b, 07c and 13; stops at the first failure
make mt-check  # the translation check (13) on its own; dropped from the thesis
make may-check # the "may" sample (06b); run again after judging it for precision and recall
make r6-purity # R6 purity (07c) from the judged worksheet
```

`make all` runs the scripts with `uv run python`. To use an existing environment
instead, run `make all PY="env PYTHONPATH=src /path/to/python"`. Any script can also be
run on its own, for example `uv run python scripts/06_score_lm.py`. Every script reads
`config/config.yaml`, the single source of paths, document lists and thresholds.

LM, the stance lexicon and FinBERT score the prose segments in `scoring_scope`: `body`
(numbered paragraphs inside the statement body, without headings) or `document` (every
prose segment). The primary scope is `body`. Step 4.2, body against whole document, is
run by setting `scoring_scope: document` and running 06 to 15 again; every output that
depends on the scope is then written with `_document` in its name, so the body outputs
are never replaced.

| script | what it does | main outputs |
|---|---|---|
| `01_registry.py` | Generates the registry rows; never replaces an existing registry (`--keep-existing` keeps it and succeeds) | `data/registry/corpus_registry.csv` |
| `01b_validate_registry.py` | Checks the hand-entered policy facts and the PDF paths | (exit status) |
| `02_extract.py` | Extracts English text with pdfplumber | `data/interim/*.en.txt` |
| `02_splits.py` | Checks the lexicon split against its seeded draw | (exit status) |
| `03_segment.py` | Segments into sentences, flags prose and labels sections from the statements' headings | `data/interim/*.segments.parquet` |
| `03b_headings.py` | Lists every heading per statement | `reports/headings.csv` |
| `03c_body_scope.py` | Prose segments, body segments and body share per statement | `reports/body_scope.csv` |
| `04_baseline.py` | Checks segment counts against the accepted baseline (accepting a new baseline is a separate, manual step) | (exit status) |
| `05_comparability.py` | Length, pages, prose and translation note per statement | `reports/comparability.csv` |
| `06_score_lm.py` | Loughran-McDonald proportions per statement | `data/processed/lm_scores.csv` |
| `06b_lm_may_check.py` | Seeded sample of "may" tokens from lexicon_dev, stratified by the month rule's verdict, to be judged; once judged, the rule's weighted precision and recall; `make may-check` only | `reports/lm_may_check.csv` |
| `06c_lm_word_shares.py` | Share of each statement's uncertainty hits that are the configured words (risk words, REVISED), both scopes | `reports/lm_word_shares.csv` |
| `07_derive_lexicon.py` | R1 counts on lexicon_dev prose in `scoring_scope` (the body); writes only the withheld block, never an entry or a frozen lexicon | `reports/r1_counts.csv` |
| `07b_audit.py` | R6 worksheet of scored hits and held occurrences on lexicon_dev prose in `scoring_scope`, with empty judgement columns, and a per-term summary | `reports/r6_worksheet.csv`, `reports/r6_summary.csv` |
| `07c_r6_purity.py` | R6 purity with its n per term, direction word and hold word, from the judged worksheet; `make r6-purity` only | `reports/r6_purity.csv` |
| `08_score_finbert.py` | FinBERT probabilities per sentence and per statement | `data/processed/finbert_*.csv` |
| `09_stance_oos.py` | Stance scores of every statement (the one scoring of held-out statements); fits against the policy rate | `data/processed/stance_scores.csv`, `reports/stance_oos.*` |
| `10_h1.py` | H1: primary and exploratory associations, leave-one-out, figure | `reports/h1_*` |
| `11_h2.py` | H2 on uncertainty: Cohen's d with a seeded bootstrap interval, leave-one-out, figure; modal confidence as group means only (`h2.modal_confidence`) | `reports/h2_*` |
| `12_agreement.py` | Agreement between FinBERT, net stance and LM uncertainty | `reports/agreement*` |
| `13_mt_check.py` | Devanagari audit, IndicTrans2 translation and the same measures on it; `make mt-check` only | `reports/mt_*` |
| `14_sensitivity.py` | H1 primary result under lexicon variants | `reports/sensitivity.*` |
| `15_thesis_outputs.py` | Final figures and tables | `reports/figures/`, `reports/tables/` |

## Where each thesis figure and table comes from

`scripts/15_thesis_outputs.py` builds them all, and only from what the earlier scripts
wrote: it scores and fits nothing. It writes nothing at all unless every input exists
and is consistent. Each figure is written as both PDF and PNG.

| file in `reports/figures/` | shows | built from | written by |
|---|---|---|---|
| `fig_stance_policy_rate`, `fig_stance_policy_rate_excluding_rate_terms` | policy rate, hawkish and dovish intensity, and net stance by fiscal year, with each rate_type change marked; one figure per stance version (all terms, excluding rate terms) | `data/processed/stance_scores.csv`, registry rate facts | 09, registry |
| `fig_uncertainty_shocks` | LM uncertainty by fiscal year, with shock statements marked | `data/processed/lm_scores.csv`, `periods.shock` | 06, config |
| `fig_agreement` | FinBERT against net stance, and FinBERT neutral share against LM uncertainty, with the largest rank disagreements named | `reports/agreement.csv`, `reports/agreement_documents.csv` | 12 (from 06, 08, 09) |
| `fig_robustness`, `fig_robustness_excluding_rate_terms` | the H1 primary correlations under each lexicon variant (sensitivity.variants: window, drop_one); one figure per stance version | `reports/sensitivity.csv` | 14 |

| file in `reports/tables/` (CSV and LaTeX) | from |
|---|---|
| `table_corpus` | stance scores (09), LM scores (06), registry |
| `table_stance_oos` | `reports/stance_oos.csv` (09) |
| `table_h1_primary`, `table_h1_exploratory`, `table_h1_direction_means` | `reports/h1_*.csv` (10) |
| `table_h2` | `reports/h2_effects.csv` (11) |
| `table_agreement` | `reports/agreement.csv` (12) |
| `table_robustness` | `reports/sensitivity.csv` (14) |
| `table_mt_check` | `reports/mt_check.csv` (13), only when the optional check has run |

## Repository layout

- `config/config.yaml`: all settings.
- `src/nrbnlp/`: the package.
- `scripts/`: the pipeline steps above.
- `tests/`: unit tests on synthetic data.
- `data/registry/`, `data/stance_lexicon/`, `data/baselines/`: tracked inputs.
- `data/raw/`, `data/lexicons/`, `data/interim/`, `data/processed/`: local only, never committed.
- `reports/`: tables, figures and reports.
