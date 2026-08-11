# Commit plan: one module, one commit

Each row is a self-contained, committable unit. Commit in order; the pipeline
runs in the same order. Suggested Conventional-Commit messages included.

| # | Module / files | Commit message | What it delivers |
|---|----------------|----------------|------------------|
| 0 | `pyproject.toml`, `requirements.txt`, `.gitignore`, `Makefile`, `config/config.yaml`, `src/nrbnlp/__init__.py` | `chore: scaffold project, config, and build` | Installable package, central config, ignore rules, task runner. |
| 1 | `src/nrbnlp/config.py` | `feat(config): dotted config loader with path resolution` | Single source of truth; no hard-coded paths downstream. |
| 2 | `src/nrbnlp/registry.py`, `scripts/01_build_registry.py` | `feat(registry): build post-2019 bilingual corpus registry` | Per-document metadata table linking both source PDFs. |
| 3 | `src/nrbnlp/extraction.py`, `scripts/02_extract_text.py` | `feat(extraction): EN/NE PDF extraction + Devanagari audit` | Text extraction with the fragile-step quality gate + OCR hook. |
| 3b | `src/nrbnlp/legacy_fonts.py`, `scripts/02b_audit_legacy_decoding.py`, `tests/test_legacy_fonts.py` | `feat(extraction): decode legacy Preeti/Himali fonts to Unicode` | The NRB Nepali PDFs are legacy-font encoded; without this every Devanagari extraction is ASCII noise. Ships the mapping, its OCR cross-check, and corpus-derived tests. |
| 4 | `src/nrbnlp/preprocessing.py` | `feat(preprocessing): cleaning + EN/NE sentence segmentation` | Whitespace/hyphen cleanup; danda-aware NE split; modal-preserving tokeniser. |
| 5 | `src/nrbnlp/translation.py`, `scripts/03_translate.py` | `feat(translation): IndicTrans2 NE->EN sentence translation` | Machine-translated English + sentence JSON for alignment. |
| 6 | `src/nrbnlp/lm_scoring.py`, `data/lexicons/README.md` | `feat(lm): Loughran-McDonald scoring (uncertainty, modals)` | Primary H2 measure + forward-guidance confidence gauge. |
| 7 | `src/nrbnlp/stance_index.py`, `data/stance_lexicon/hawkish_dovish.yaml` | `feat(stance): hawkish-dovish index from domain lexicon` | Directional stance score in [-1, 1] (H1 input). |
| 8 | `src/nrbnlp/finbert.py` | `feat(finbert): sentence-level tone inference + doc aggregate` | Complementary tone measure, length-weighted. |
| 9 | `src/nrbnlp/alignment.py`, `scripts/05_align_sentences.py` | `feat(align): multilingual sentence alignment MT vs NRB-EN` | Paired sentences so the FinBERT agreement stat has power. |
| 10 | `src/nrbnlp/validation.py`, `scripts/06_validate.py` | `feat(gate): agreement metrics + PASS/PARTIAL/FAIL decision` | The decision gate itself. |
| 11 | `src/nrbnlp/reporting.py` | `feat(report): decision JSON, markdown summary, plots` | Thesis-ready artefacts. |
| 12 | `scripts/04_score_measures.py` | `feat(pipeline): score both English renderings end-to-end` | Wires modules 6-8 over MT + human English. |
| 13 | `tests/test_core.py` | `test: cover LM, stance, agreement, decision logic` | Fast, model-free correctness tests. |

Notes
- Modules 6-8 are independent scorers; commit them separately even though one
  script (Stage 04) drives all three, which keeps each measurement instrument
  reviewable on its own, which matters for the methodology write-up.
- The `data/` contents (PDFs, LM dictionary) are never committed; only code and
  the seed stance lexicon are.
