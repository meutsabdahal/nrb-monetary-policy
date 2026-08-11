# NRB Monetary Policy NLP: Post-2019 Validation Gate

Initial experiment for the thesis *Measuring Policy Stance and Epistemic
Uncertainty in Nepal Rastra Bank Monetary Policy Communication*. Before
translating the pre-2019 Devanagari corpus and building the full 2010–2024
series, this pipeline **validates the machine-translation approach** on the
post-2019 documents that exist in both Devanagari and NRB-English.

## The question this answers

NRB's English is an *unofficial human translation* of an authoritative Nepali
original. So there is no native English text anywhere in the corpus. The plan
is to measure **MT-of-Nepali** consistently across the whole span. This
experiment asks: *does my IndicTrans2 pipeline produce tone/uncertainty
measurements that agree with NRB's human translation of the same document?*

- **PASS** (agree on level and shape) → translate pre-2019, build 2010–2024.
- **PARTIAL** (agree on shape, not level) → analysis valid for *relative*
  movement; caveat absolute-level claims.
- **FAIL** (shape disagreement) → don't MT-everything; human-translate the
  critical documents (2015 earthquake first) or scope down.

## Pipeline (each stage = one script)

```
01_build_registry   -> data/registry/corpus_registry.csv
02_extract_text     -> EN/NE text + reports/extraction_audit.csv  (Devanagari audit)
02b_audit_legacy_decoding -> reports/legacy_decoding_audit.csv    (decoder evidence)
03_translate        -> MT-English via IndicTrans2 (npi_Deva -> eng_Latn)
04_score_measures   -> LM + stance + FinBERT on BOTH English renderings
05_align_sentences  -> MT vs NRB-English sentence pairs (multilingual embeddings)
06_validate         -> agreement metrics + decision gate + report + plots
```

## Measurement stack

| Instrument | Output | Role |
|-----------|--------|------|
| Loughran-McDonald | uncertainty proportion, modal ratios | **primary H2**; forward-guidance confidence |
| Hawkish-dovish index | net stance in [-1, 1] | H1 input |
| FinBERT (inference only) | sentence tone, doc aggregate | complementary tone |

## Setup

```bash
pip install -e .
pip install git+https://github.com/VarunGumma/IndicTransToolkit.git   # for stage 03
python -c "import nltk; nltk.download('punkt'); nltk.download('punkt_tab')"
```

Download the Loughran-McDonald Master Dictionary into `data/lexicons/`
(see `data/lexicons/README.md`). Place PDFs as `data/raw/{en,ne}/<doc_id>.pdf`,
or keep NRB's own filenames, which stage 01 matches on their Bikram Sambat
year pair (`Monetary Policy for 19-20 (76-77).pdf` → `mp_2076_77`).

All paths live in `config/config.yaml` and are resolved relative to the project
root, so the repository works from any checkout location and any working
directory. Set `NRBNLP_ROOT` to override root detection.

## Run

```bash
make all        # registry -> extract -> translate -> score -> align -> validate
make test       # fast, model-free correctness tests
```

## Before you trust a number

- **Fill the registry.** `governor`, `policy_rate`, `rate_direction` are blank
  by design; populate from verified NRB sources. H1 depends on them; never
  guess.
- **Read the Devanagari audit.** `reports/extraction_audit.csv` flags garbled
  extractions. Every NRB Nepali PDF in this corpus is typeset in legacy 8-bit
  fonts (Preeti and relatives) whose glyphs sit on Latin codepoints, so a plain
  `pdfplumber` extraction returns ASCII carrier text at Devanagari ratio 0.00.
  `nrbnlp.legacy_fonts` decodes those runs; anything the mapping does not cover
  is counted (`unmapped_chars`), never guessed. Documents that still fail the
  audit need OCR (`pip install .[ocr]` + system tesseract `nep` pack).
- **Read the decoding audit.** `make decode-audit` cross-checks the decoder
  against Tesseract `nep` OCR of sampled pages and lists every unmapped
  codepoint with the words it occurs in. The decoder is a hand-built mapping
  table, so it is evidence, not assertion, exactly like the stance lexicon.
- **Eyeball the 2015-adjacent translations yourself.** You read Nepali; one bad
  translation on a shock-period document distorts H2.
- **The stance lexicon is a seed.** `data/stance_lexicon/hawkish_dovish.yaml`
  must be validated against NRB's glossary and Apel & Blix Grimaldi (2012),
  with every change logged. It's the softest validity link.
- **Seven paired documents is small.** Lean on the sentence-level FinBERT
  statistics for power; treat the document-level LM comparison as corroboration.

## Constraints honoured

CPU-only / Colab-free feasible (distilled IndicTrans2, MiniLM aligner, FinBERT
inference). No fine-tuning. Fully reproducible, open-source stack.

## Layout

```
config/config.yaml        all paths, model ids, thresholds
src/nrbnlp/               the 11 modules
scripts/                  numbered stage runners
tests/                    model-free unit tests
COMMIT_PLAN.md            module -> commit mapping
```
