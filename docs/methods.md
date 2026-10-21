# Methods

The pipeline in detail: what each step does, the design choices that shape every
result, the configuration keys, and the guards that stop a step from running on inputs
it must not use. The project overview is in the [README](../README.md); the reasons
behind each decision are in [decisions.md](decisions.md).

## Design choices that shape every result

- **The body is the primary scoring scope.** LM, the stance lexicon and FinBERT score
  the prose segments in `scoring_scope`.
  - **`body`, the primary scope:** prose in numbered paragraphs inside the statement
    body, without headings, the contents or back matter.
  - **`document`:** every prose segment, the step 4.2 check (decision 7).
    `make document-scope` runs it, and `make all` includes it.
  - **Separate outputs:** every scope-dependent output of the document scope has
    `_document` in its name, so no body output is replaced.
- **Two stance versions (S12).** Every stance figure is given twice:
  - with all terms;
  - excluding the rate terms ("bank rate", "policy rate"; `stance.rate_terms`), with
    names ending in `_excluding_rate_terms`.

  Without the rate terms, another instrument can take a freed direction word
  (limitation 18).
- **A blind, frozen lexicon.**
  - **The split** into lexicon_dev and lexicon_test was drawn once, on 2026-10-16, with
    a fixed seed (`splits`), and is never edited.
  - **The derivation set:** the lexicon was derived and audited on the seven lexicon_dev
    statements in `splits.lexicon_derivation_docs`, without reading any rate data.
    mp_2066_67, whose PDF was found after the freeze, is lexicon_dev for the analysis
    but took no part in deriving the lexicon.
  - **The freeze:** the lexicon file and the scoring settings it reads hash to
    `40b1dd07b762` (`stance.frozen_lexicon_sha256`, git tag `lexicon-v1-frozen`).
- **One held-out scoring.**
  - The nine lexicon_test statements were scored once with the frozen lexicon, in step
    8.10 (`notes/experiments/2026-10-20_stance-oos-heldout.md`).
  - A later run of 09 reproduces that scoring with the same lexicon. It is not a new
    held-out test.
  - Rescoring held-out statements with variant lexicons (14) needs the user's permission.
- **The translation check is dropped.**
  - **The plan:** IndicTrans2 on the Nepali originals was planned as an optional
    robustness check.
  - **Why it is dropped:** the Nepali PDFs use the legacy Preeti font, so their text
    extracts as Latin letters, not Devanagari, and the audit in `13_mt_check.py` stops
    there (decision 10).
  - **Where it runs:** only through `make mt-check`.

## The steps

| script | what it does | main outputs |
|---|---|---|
| `01_registry.py` | Generates the registry rows; never replaces an existing registry (`--keep-existing` keeps it and succeeds) | `data/registry/corpus_registry.csv` |
| `01b_validate_registry.py` | Checks the hand-entered policy facts and the PDF paths | (exit status) |
| `02_extract.py` | Extracts English text with pdfplumber; flags sideways pages | `data/interim/*.en.txt` |
| `02_splits.py` | Checks the lexicon split against its seeded draw | (exit status) |
| `03_segment.py` | Segments into sentences, flags prose and debris, labels sections from the statements' headings | `data/interim/*.segments.parquet` |
| `03b_headings.py` | Lists every heading per statement | `reports/headings.csv` |
| `03c_body_scope.py` | Prose segments, body segments and body share per statement | `reports/body_scope.csv` |
| `04_baseline.py` | Checks segment counts against the accepted baseline; accepting a new baseline is a separate, manual step | (exit status) |
| `05_comparability.py` | Length, pages, prose and translation note per statement | `reports/comparability.csv` |
| `06_score_lm.py` | Loughran-McDonald counts and proportions per statement | `data/processed/lm_scores.csv` |
| `06b_lm_may_check.py` | A seeded sample of "may" from the derivation set to be judged, then the month rule's precision and recall (`make may-check`) | `reports/lm_may_check.csv` |
| `06c_lm_word_shares.py` | Share of each statement's uncertainty hits that are risk words or REVISED, both scopes | `reports/lm_word_shares.csv` |
| `07_derive_lexicon.py` | R1 counts on the derivation set's body prose; with the lexicon frozen, checks that R1 reproduces its withheld block | `reports/r1_counts.csv` |
| `07b_audit.py` | The R6 worksheet of scored hits and held occurrences, keeping existing judgements, and a per-term summary | `reports/r6_worksheet.csv`, `reports/r6_summary.csv` |
| `07c_r6_purity.py` | R6 purity per term, direction word and hold word from the judged worksheet (`make r6-purity`) | `reports/r6_purity.csv` |
| `08_score_finbert.py` | FinBERT probabilities per sentence (cached per statement) and per statement | `data/processed/finbert_*.csv` |
| `09_stance_oos.py` | Stance scores of every statement, both versions; fits on the policy rate on lexicon_dev, held-out residuals, all documents and leave-one-out | `data/processed/stance_scores.csv`, `reports/stance_oos.*` |
| `09b_stance_oos_summary.py` | Rewrites the stance summary from the saved table, scoring nothing (`make oos-summary`) | `reports/stance_oos.md` |
| `09c_rq2_funnel.py` | RQ2 funnel: segments at each stage from all segments, through those containing a stance term (an instrument or one-way term), to a scored hit, per statement and in total, from the saved segments and the frozen lexicon; refuses unless its counts reproduce the saved stance scores | `reports/rq2_funnel.csv` |
| `10_h1.py` | H1: primary and exploratory associations, leave-one-out, figure | `reports/h1_*` |
| `11_h2.py` | H2: Cohen's d with a seeded bootstrap interval, leave-one-out, figure; modal confidence as group means only | `reports/h2_*` |
| `11b_h2_excluding_risk.py` | The declared H2 variant without RISK, RISKS and RISKY | `reports/h2_excluding_risk*` |
| `11c_h2_exploratory.py` | Exploratory: the time trend of uncertainty, and each shock statement against its neighbours | `reports/h2_exploratory.*` |
| `12_agreement.py` | Agreement between FinBERT, net stance (both versions) and LM uncertainty, with the statements and sentences behind the largest gaps | `reports/agreement*` |
| `13_mt_check.py` | Devanagari audit, translation and the same measures on it (`make mt-check`; dropped) | `reports/mt_*` |
| `14_sensitivity.py` | H1 primary result under each R4 window, each term dropped, and the document scope, both versions | `reports/sensitivity.*` |
| `15_thesis_outputs.py` | Thesis figures and tables, from the earlier outputs only | `reports/figures/fig_*`, `reports/tables/` |

## Make targets

```
make install         # uv sync, all dependency groups, CPU-only torch
make test            # unit tests, all on synthetic data
make lint            # ruff check and format check
make all             # every step above in order except 06b, 07c, 09b and 13
make document-scope  # 06, 08, 09, 10 and 11 with scoring_scope document (inside make all)
make oos-summary     # 09b
make may-check       # 06b
make r6-purity       # 07c
make mt-check        # 13, the dropped translation check
```

- **The interpreter:** `make all` runs each script with `uv run python`; set
  `PY="uv run --locked python"` to require the lock.
- **The config:** every script reads `config/config.yaml`, or the file given with
  `--config`. `make document-scope` writes `config/document_scope.yaml` (git-ignored),
  a copy that differs only in `scoring_scope`.

## Configuration keys

`config/config.yaml` is the single source of paths, document lists, splits and
thresholds; no script hard-codes one. Its config hash is recorded in every log and
summary.

| section | what it holds |
|---|---|
| `corpus`, `paths` | the fiscal-year range; the folders for the raw PDFs and the interim files |
| `registry` | the registry path, the PDF naming pattern, the required cells (including `rate_status`) |
| `extraction`, `segmentation` | the sideways-page threshold; sentence rules, the prose minimum (5 words), running headers, heading detection |
| `baseline`, `comparability` | the accepted segment counts and their 2% tolerance; the length check |
| `scoring_scope` | `body` (primary) or `document` |
| `lm` | the dictionary path, positive years only, the month rule for "may" (`may_month`), the "may" check, word shares |
| `finbert` | the model, its pinned revision, batch size and maximum length (512) |
| `stance` | the lexicon file and its frozen digest; the scoring settings in the digest (hold words, blocked collocations, tie rule, negators and window, rate terms, other central banks); the R1 and R6 reports; the two versions |
| `splits` | the seed and the drawn lexicon_dev and lexicon_test lists, never edited; the pinned derivation set |
| `periods` | the shock statements, chosen by the user, and `confirmed` |
| `h1`, `h2` | output paths; H2's bootstrap seed, draws and interval, the role of modal confidence, the exploratory neighbours |
| `agreement` | how many statements and sentences to show per comparison |
| `sensitivity` | windows (8, 12, 16), the drops shown (5), the variants, the risk family, `allow_held_out_variants` |
| `thesis` | the figure and table names |
| `mt` | the dropped translation check |

## Guards

Each guard is enforced in code and covered by tests. A step that refuses writes nothing
and says why.

- **Registry (01b).** Every required cell is filled, and every PDF is present unless the
  statement is marked unavailable with a reason. A blank rate cell needs a `rate_status`
  that explains it.
- **Split (02_splits, tests).** The lexicon_dev and lexicon_test lists must match a draw
  from the configured seed.
- **Segmentation (04).** Segment counts must stay within the baseline's tolerance. Only
  the user accepts a new baseline.
- **Lexicon derivation (07, 07b, 07c).**
  - `nrbnlp.splits.guard_lexicon_inputs` runs before anything is read. It refuses a
    lexicon_test statement, a statement outside the derivation set, or any registry rate
    column.
  - With the lexicon frozen, 07 never rewrites it, and refuses if R1 would change its
    withheld block.
- **The frozen digest (tests).** The lexicon file and its scoring settings must hash to
  `stance.frozen_lexicon_sha256`.
- **Held-out scoring (09).**
  - Nothing about rates is read until the lexicon has terms and is frozen.
  - Blank or invalid rates stop the run.
  - Held-out scores made with another lexicon are never replaced.
  - The document scope runs only after the body scores exist.
- **Analyses on stance scores (09b, 10, 14, 15).** The saved scores must carry the
  frozen digest. 10 and 14 check this before they read any rate.
- **14.**
  - **Permission:** `sensitivity.allow_held_out_variants` must be true.
  - **Reproduction:** rescoring with the frozen lexicon must reproduce the saved body
    scores, and the document-scope scores when they exist.
- **Shock periods (11, 11b, 11c, 15).** No LM measure is read until every shock list is
  filled, each statement has a release date and LM scores, and `periods.confirmed` is
  true.
- **Recounts (11b, 12).** Values recomputed from the segments must reproduce the saved
  document values.
- **Thesis outputs (15).** Nothing is written unless every input exists and is
  consistent. Every report is read with each float exactly as written.
- **Figures (tests).** No text covers data or other text (`nrbnlp.figures.overlaps`).

## Reproducing the results

1. **Clone** the repository.
2. **Supply the data:**
   - the English PDFs in `data/raw/en/` (the Nepali ones in `data/raw/ne/` serve only the
     dropped check);
   - the Loughran-McDonald CSV at `lm.dictionary`.
3. **Build the environment:** `uv sync --locked --all-groups`.
4. **Run:** `make all PY="uv run --locked python"`.

On 2026-10-20 this was done from a fresh clone, with no interim or processed data
(`notes/experiments/2026-10-20_clean-rerun.md`):

- **Time:** about 21 minutes, of which 7 for FinBERT without its cache.
- **What matched:** every CSV, LaTeX table, PNG and PDF that `make all` writes under
  `reports/` (70 files), and every file in `data/processed/` and `data/interim/`.
- **What differs by design:** the Markdown summaries, in their "Written" line (time and
  config hash).
- **Not `make all` outputs:** these files in `reports/` stay as committed:
  - the hand-written `stance_oos_heldout.md`;
  - the judged `r6_worksheet.csv` and `lm_may_check.csv`;
  - `r6_purity.csv`;
  - `mt_audit.csv`.
- **One machine:** byte identity on another machine (other BLAS libraries or fonts) is
  untested.

## Where each thesis figure and table comes from

`15_thesis_outputs.py` scores and fits nothing. Each figure is written as a 300 dpi
PNG, 6.3 inches wide, in the shared thesis style of `nrbnlp.plotstyle`:

- **Type and chrome:** 9 pt DejaVu Sans with 8 pt ticks on white; hairline horizontal
  gridlines only; no top or right spine.
- **Fixed colour roles:** hawkish `#2a78d6`, dovish `#eb6834`, net stance `#6250d6`,
  LM uncertainty `#199e70`, shock statements `#e34948`, the policy rate `#52514e`
  (context), the exploratory trend `#898781`.
- **The excluding-rate-terms version** is always the lighter tint of the same colour,
  with a dashed line and hollow markers.
- **Marks:** the marker's shape is the rate era (circle bank rate, square repo rate),
  and a hollow marker is a held-out statement. In a panel that shows only the excluding
  version, every marker is hollow, so held-out statements are not told apart there.
- **Labels:** the Gregorian fiscal year over the Bikram Sambat one; plain names, no code
  names. Point labels never cover a marker or another label (`nrbnlp.figures`).

| output | shows | built from |
|---|---|---|
| `fig_stance_policy_rate` | (a) policy rate, (b) hawkish and (c) dovish intensity, (d) net stance by fiscal year, both versions overlaid, eras divided, held-out statements hollow | stance scores (09), registry |
| `fig_h1_scatter` | each intensity against the policy rate, rows hawkish and dovish, columns the versions, with the pooled rho and n of the H1 table; only the extremes named | stance scores (09), `reports/h1_associations.csv` (10), registry |
| `fig_uncertainty_shocks` | LM uncertainty in percent of body words by fiscal year, shock statements marked and named beside their points, a least-squares trend labelled exploratory | LM scores (06), `periods.shock` |
| `fig_agreement` | FinBERT against net stance (both versions) and FinBERT neutral share against LM uncertainty, rho and n in a corner, largest rank gaps named | `reports/agreement*.csv` (12) |
| `fig_robustness` | Spearman's rho with the policy rate under each variant (document scope, each window, the largest drops), one panel per measure and era, both versions | `reports/sensitivity.csv` (14) |
| `fig_rq2_funnel` | segments at each stage from all segments to a scored hit, all 17 statements, with each stage's share of the one before | `reports/rq2_funnel.csv` (09c) |
| `table_corpus` | the statements analysed | stance scores (09), LM scores (06), registry |
| `table_stance_oos` | development and all-document fits | `reports/stance_oos.csv` (09) |
| `table_h1_primary`, `table_h1_exploratory`, `table_h1_direction_means` | H1 | `reports/h1_*.csv` (10) |
| `table_h2` | H2 | `reports/h2_effects.csv` (11) |
| `table_agreement` | agreement | `reports/agreement.csv` (12) |
| `table_robustness` | sensitivity, both versions | `reports/sensitivity.csv` (14) |
