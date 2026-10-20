# NRB monetary policy statements: stance and epistemic uncertainty

Code for the MSc thesis "A Longitudinal Natural Language Processing Analysis of Nepal
Rastra Bank Monetary Policy Documents to Quantify Policy Stance and Epistemic
Uncertainty".

## Purpose

This is a measurement study, not a forecasting one. It builds and checks two text
measures over NRB's annual English monetary policy statements, FY 2066/67 to 2082/83
(2009/10 to 2025/26), 17 statements:

- **Policy stance (hawkish against dovish).** A rule-governed lexicon gives hawkish and
  dovish intensity, each per 100 prose segments, reported separately. Net stance is a
  secondary figure. The inclusion rules, the scoring spec and the terms are in
  `data/stance_lexicon/hawkish_dovish.yaml`.
- **Epistemic uncertainty.** The Loughran-McDonald Uncertainty word list gives the share
  of prose words, with no stopword removal. A word counts only when its dictionary year
  is positive, and "may" the month counts in no list (`lm` in config). Modal confidence
  is reported, as a descriptive figure only.

Neither measure is sentiment or tone. FinBERT (ProsusAI/finbert, inference only) is a
comparison instrument, never ground truth.

- **H1 (primary):** text-measured stance relates to the level of the policy rate. Its
  relation to the next rate change is exploratory only.
- **H2:** uncertainty is higher in shock statements. The effect size is Cohen's d.

Every p-value in the outputs is labelled diagnostic. The stated limitations are in
`notes/limitations.md`, and every run is logged in `notes/experiments/`.

## Design choices that shape every result

- **The body is the primary scoring scope.** LM, the stance lexicon and FinBERT score
  the prose segments in `scoring_scope`.
  - **`body`, the primary scope:** prose in numbered paragraphs inside the statement
    body, without headings, the contents or back matter.
  - **`document`:** every prose segment, the step 4.2 check (decision 7). `make
    document-scope` runs it, and `make all` includes it.
  - **Separate outputs:** every output that depends on the scope is written with
    `_document` in its name, so the body outputs are never replaced.
- **Two stance versions (S12).** Every stance figure is given twice:
  - with all terms;
  - excluding the rate terms ("bank rate", "policy rate", `stance.rate_terms`), with
    names ending in `_excluding_rate_terms`.

  Without the rate terms, another instrument can take a freed direction word
  (limitation 18).
- **A frozen lexicon and a pinned derivation set.**
  - **The split:** lexicon_dev and lexicon_test (`splits`) were drawn once, on
    2026-10-16, and are never edited.
  - **The derivation set:** the lexicon was derived and audited on the 7 lexicon_dev
    statements in `splits.lexicon_derivation_docs`. mp_2066_67, whose PDF was found
    after the freeze, is lexicon_dev for the analysis but took no part in deriving the
    lexicon.
  - **The freeze:** the lexicon is frozen as `40b1dd07b762`
    (`stance.frozen_lexicon_sha256`, git tag `lexicon-v1-frozen`).
  - **The one held-out test:** held-out statements were scored once with it, in step
    8.10. Any later run of 09 reproduces that scoring with the same frozen lexicon; it
    is not a new held-out test.
- **The translation check is dropped.** IndicTrans2 on the Nepali originals was planned
  as an optional robustness check. The Nepali PDFs use the legacy Preeti font, so their
  text extracts as Latin letters, not Devanagari, and the audit in `13_mt_check.py`
  stops there (decision 10). It runs only through `make mt-check`, never in `make all`,
  and the thesis does not use it.

## Data you must supply

None of these are in the repository.

| what | where | notes |
|---|---|---|
| English statement PDFs | `data/raw/en/` | Named as `registry.pdf_name` in `config/config.yaml`: `Monetary Policy for {ad} ({bs}).pdf`, for example `Monetary Policy for 10-11 (67-68).pdf` for FY 2067/68. Each registry row's `rate_source` cites the statement's URL on nrb.org.np. |
| Nepali statement PDFs | `data/raw/ne/` | Same names. Needed only for the dropped translation check. |
| Loughran-McDonald Master Dictionary | `data/lexicons/Loughran-McDonald_MasterDictionary_1993-2025.csv` | Licensed; download it from the authors. The path is `lm.dictionary` in config. |

The policy facts (release date, governor, policy rate, rate type, rate change, direction,
`rate_status` and source) are tracked in `data/registry/corpus_registry.csv`, entered by
hand from NRB sources; see `data/registry/README.md`.

Models are downloaded on first use from Hugging Face, at the revisions pinned in config,
into the user's Hugging Face cache:

- **FinBERT:** `finbert.revision`.
- **IndicTrans2 distilled:** `mt.revision`. Only the dropped translation check uses it.
  The repository is gated, so it needs a Hugging Face account with access, logged in on
  the machine. It runs the model's own code (`trust_remote_code`).

## Decisions the pipeline waits for

Several steps refuse to run until a person has made a decision and recorded it in a
tracked file. This is deliberate.

| decision | where it is recorded | blocks |
|---|---|---|
| Policy facts entered and every PDF present, or the statement marked unavailable with a reason | registry; `01b_validate_registry.py` must pass | everything after step 1 |
| Lexicon terms derived, audited and frozen | `frozen: true` in the lexicon file | 09 to 15 |
| Shock statements listed and their release dates confirmed | `periods.shock`, `periods.confirmed` (set) | 11, 11b, 11c, 15 |
| Variant lexicons allowed to rescore held-out statements | `sensitivity.allow_held_out_variants` (set on 2026-10-20, as decision 11 decided before the freeze) | 14, 15 |
| Each sampled "may" judged month or modal | `judgement` column of `reports/lm_may_check.csv` | 06b's precision and recall (`make may-check`) |
| Each R6 worksheet row judged | `reports/r6_worksheet.csv` | 07c's purity (`make r6-purity`) |

## How to run

```
make install         # uv, all dependency groups, CPU-only torch
make test            # unit tests, all on synthetic data
make lint            # ruff check and format check
make all             # every pipeline step in order (below); stops at the first failure
make document-scope  # 06, 08, 09, 10 and 11 with scoring_scope document (part of make all)
make oos-summary     # rewrite reports/stance_oos.md from the saved table, scoring nothing
make may-check       # the "may" sample (06b); run again after judging it
make r6-purity       # R6 purity (07c) from the judged worksheet
make mt-check        # the dropped translation check (13) on its own
```

`make all` runs the scripts with `uv run python`. To use another interpreter, run for
example `make all PY="uv run --locked python"`. Any script can also be run on its own,
for example `uv run python scripts/06_score_lm.py`. Every script reads
`config/config.yaml`, the single source of paths, document lists and thresholds; a
script given `--config` reads that file instead (`make document-scope` writes a copy
that differs only in `scoring_scope`).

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
| `06b_lm_may_check.py` | Seeded sample of "may" tokens from the derivation set, to be judged; then the month rule's precision and recall; `make may-check` only | `reports/lm_may_check.csv` |
| `06c_lm_word_shares.py` | Share of each statement's uncertainty hits that are the configured words (risk words, REVISED), both scopes | `reports/lm_word_shares.csv` |
| `07_derive_lexicon.py` | R1 counts on the derivation set's body prose; with the lexicon frozen, checks that R1 reproduces its withheld block | `reports/r1_counts.csv` |
| `07b_audit.py` | R6 worksheet of scored hits and held occurrences on the derivation set, keeping existing judgements, and a per-term summary | `reports/r6_worksheet.csv`, `reports/r6_summary.csv` |
| `07c_r6_purity.py` | R6 purity per term, direction word and hold word from the judged worksheet; `make r6-purity` only | `reports/r6_purity.csv` |
| `08_score_finbert.py` | FinBERT probabilities per sentence (cached) and per statement | `data/processed/finbert_*.csv` |
| `09_stance_oos.py` | Stance scores of every statement with the frozen lexicon, in both versions; fits against the policy rate on lexicon_dev, held-out residuals, all documents and leave-one-out | `data/processed/stance_scores.csv`, `reports/stance_oos.*` |
| `09b_stance_oos_summary.py` | Rewrites the stance summary from the saved table, scoring nothing; `make oos-summary` only | `reports/stance_oos.md` |
| `10_h1.py` | H1: primary and exploratory associations, leave-one-out, figures (both versions) | `reports/h1_*` |
| `11_h2.py` | H2 on uncertainty: Cohen's d with a seeded bootstrap interval, leave-one-out, figure; modal confidence as group means only | `reports/h2_*` |
| `11b_h2_excluding_risk.py` | The declared H2 variant: uncertainty without RISK, RISKS and RISKY | `reports/h2_excluding_risk*` |
| `11c_h2_exploratory.py` | Exploratory, not a test of H2: the time trend of uncertainty, and each shock statement against its neighbours | `reports/h2_exploratory.*` |
| `12_agreement.py` | Agreement between FinBERT, net stance (both versions) and LM uncertainty | `reports/agreement*` |
| `13_mt_check.py` | Devanagari audit, IndicTrans2 translation and the same measures on it; `make mt-check` only, dropped | `reports/mt_*` |
| `14_sensitivity.py` | H1 primary result under each R4 window, each term dropped, and the document scope, both versions | `reports/sensitivity.*` |
| `15_thesis_outputs.py` | Final figures and tables, from the earlier outputs only | `reports/figures/fig_*`, `reports/tables/` |

## How to reproduce

The full pipeline was rerun from a fresh clone on 2026-10-20
(`notes/experiments/2026-10-20_clean-rerun.md`):

1. **Clone the repository** and check out the branch or commit to reproduce.
2. **Supply the data:** put the PDFs in `data/raw/en/` and `data/raw/ne/`, and the
   Loughran-McDonald CSV in `data/lexicons/` (see above). Nothing else is needed: no
   `data/interim/`, `data/processed/` or `.env`.
3. **Build the environment from the lock only:** `uv sync --locked --all-groups`.
4. **Run:** `make all PY="uv run --locked python"`. On the CPU used it took about 21
   minutes, mostly FinBERT (7 minutes without its cache) and the sensitivity variants.

**What matches.** On the same machine, every CSV, LaTeX table, PNG and PDF that `make
all` writes under `reports/` came out byte for byte as committed (70 files), and so did
the scores in `data/processed/`. The Markdown summaries differ only in their "Written"
line, which records the time and the config hash of the run. The run of 09 inside `make
all` reproduces the step 8.10 scoring with the same frozen lexicon (the script refuses
to replace held-out scores made with any other); it is not a new held-out test.
Byte identity on another machine (other BLAS libraries or fonts) has not been tested.

**Where each output sits:**
- `data/processed/` holds the per-statement scores. It is local only, so a clone
  regenerates it.
- Some files in `reports/` are not `make all` outputs, so a rerun leaves them as
  committed:
  - the hand-written `reports/stance_oos_heldout.md`;
  - the judged inputs `reports/r6_worksheet.csv` and `reports/lm_may_check.csv`;
  - `reports/r6_purity.csv` (`make r6-purity`) and `reports/mt_audit.csv` (`make
    mt-check`).

## Where each thesis figure and table comes from

`scripts/15_thesis_outputs.py` builds them all, and only from what the earlier scripts
wrote: it scores and fits nothing, and reads every report with each float exactly as
written. It writes nothing at all unless every input exists and is consistent. Each
figure is written as both PDF and PNG; no text in a figure covers data or other text
(`nrbnlp.figures.overlaps` checks it in the tests).

| file in `reports/figures/` | shows | built from | written by |
|---|---|---|---|
| `fig_stance_policy_rate`, `fig_stance_policy_rate_excluding_rate_terms` | policy rate, hawkish and dovish intensity, and net stance by fiscal year, with each rate_type change marked; one figure per stance version | `data/processed/stance_scores.csv`, registry rate facts | 09, registry |
| `fig_uncertainty_shocks` | LM uncertainty by fiscal year, with shock statements marked | `data/processed/lm_scores.csv`, `periods.shock` | 06, config |
| `fig_agreement` | FinBERT against net stance (both versions), and FinBERT neutral share against LM uncertainty, with the largest rank disagreements named | `reports/agreement.csv`, `reports/agreement_documents.csv` | 12 (from 06, 08, 09) |
| `fig_robustness`, `fig_robustness_excluding_rate_terms` | the H1 primary correlations under the document scope, each window and the drops with the largest change; one figure per stance version | `reports/sensitivity.csv` | 14 |

| file in `reports/tables/` (CSV and LaTeX) | from |
|---|---|
| `table_corpus` | stance scores (09), LM scores (06), registry |
| `table_stance_oos` | `reports/stance_oos.csv` (09) |
| `table_h1_primary`, `table_h1_exploratory`, `table_h1_direction_means` | `reports/h1_*.csv` (10) |
| `table_h2` | `reports/h2_effects.csv` (11) |
| `table_agreement` | `reports/agreement.csv` (12) |
| `table_robustness` | `reports/sensitivity.csv` (14) |
| `table_mt_check` | `reports/mt_check.csv` (13), only if the dropped check is ever run |

## Repository layout

- `config/config.yaml`: all settings.
- `src/nrbnlp/`: the package.
- `scripts/`: the pipeline steps above.
- `tests/`: unit tests on synthetic data.
- `data/registry/`, `data/stance_lexicon/`, `data/baselines/`: tracked inputs.
- `data/raw/`, `data/lexicons/`, `data/interim/`, `data/processed/`: local only, never committed.
- `reports/`: tables, figures and reports.
- `notes/experiments/`: one log per run; `notes/limitations.md`: the stated limitations.
