# FinBERT scores of statement prose (comparison instrument)

- **Date:** 2026-10-18 (run from 08:48:13 to 08:53:27 +0545)
- **Question:** For each statement's prose, what do ProsusAI/finbert's per-sentence probabilities give as a document score (length-weighted mean of P(positive) - P(negative)) and as label shares? FinBERT is a comparison instrument only, not a measure of stance or uncertainty (AGENTS.md section 4).
- **Config hash:** `3abea7deaa59`. This is the first hash with the `finbert` section (`model`, `revision`, `batch_size`, `max_length`, `cache_name`, `sentences`, `path`).

## Settings, fixed before the run

- **Model:** `ProsusAI/finbert` at commit `4556d13015211d73dccd3fdd39d39232506f3e43`. This is the commit cached locally as the repository's `refs/main`, and its weights are `pytorch_model.bin`. It is pinned in config so that every run loads the same weights.
  - The model is loaded with `use_safetensors=False`, and with `DISABLE_SAFETENSORS_CONVERSION=true`. Without that setting, transformers 4.57 loads the `.bin` file and starts a background thread that looks for a safetensors copy on the Hub, and may request one.
  - Labels are read from the model's `id2label` (0 positive, 1 negative, 2 neutral) and must be exactly those three.
- **Inference only, on CPU:**
  - The model is in evaluation mode, inside `torch.inference_mode()`.
  - torch 2.14.1+cpu and transformers 4.57.6, the CPU-only install.
  - Nothing is trained or tuned.
- **batch_size:** 16. This setting only affects speed. Sentences are batched in order of length to cut padding, and results are returned in input order.
- **max_length:** 512 word pieces, [CLS] and [SEP] included. This is the model's own limit (`max_position_embeddings` 512). A longer sentence is truncated to that length and flagged `truncated`.
- **Input:** prose segments only (`is_prose`), one segment per input. Segments are sentences from `nrbnlp.segmentation`. Debris is never scored.
- **Per sentence:**
  - word pieces (without [CLS] and [SEP])
  - truncated
  - P(positive), P(negative) and P(neutral), the softmax of the logits
  - label, the most probable of the three
- **Per document:**
  - `pos_minus_neg`: the mean of P(positive) - P(negative), weighted by each sentence's length in words. A word is a token of `nrbnlp.lm_scoring.words`, the same tokens as the LM denominators and the stance distances. Numbers are not words.
  - `share_positive`, `share_negative`, `share_neutral`: each label's share of sentences, not weighted.
  - Sentences, words and truncated sentences are also reported.
- **Weighting choice:** the prompt said "length-weighted" without naming a length, so I chose words over word pieces. Word pieces would give number-heavy rows more weight, because the tokenizer splits figures into many pieces.
- **Cache:**
  - There is one file per document, `data/interim/{doc_id}.finbert.cache.json`.
  - The key includes the model, revision, batch size, max length, the torch and transformers versions, and the sha256 of the document's prose texts in order.
  - A rerun reuses the cache only when the whole key matches, and otherwise scores the document again and replaces the file.
  - The model is loaded only if some document is not in the cache.
- **Tests:** `tests/test_finbert.py`, 17 tests. None downloads or loads FinBERT. `classify` runs on a two-layer random BERT with FinBERT's labels and a 17-entry vocabulary built in the test. The tests cover:
  - probabilities summing to 1, with the label as the argmax
  - input order kept when batches are sorted by length (results match scoring each text alone)
  - piece counts, and truncation at exactly `max_length - 2` pieces
  - unknown words still scored
  - empty input
  - refusal of a model with other labels
  - a hand-computed weighted mean, (5 x 0.6 + 2 x -0.7 + 4 x 0) / 11, where numbers in a sentence are not words
  - label shares counted over sentences, not words
  - NaN for a document with no sentences
  - a rerun read from the cache without calling the model
  - the cache refused after a change of revision, model, batch size, max length or prose

  The full suite passes (233 tests), and `ruff check` and `ruff format --check` are clean.

## Command

```
uv run python scripts/08_score_finbert.py
```

Exit 0. The code was not yet committed at the run: `src/nrbnlp/finbert.py`, `scripts/08_score_finbert.py`, `tests/test_finbert.py` and the `finbert` section of `config/config.yaml` were new or modified in the working tree. They were committed after the run, unchanged, as `0a94656` (08:56:32 +0545).

## Result

Saved to `data/processed/finbert_scores.csv` (per document, sha256 `9a9bef945ddf...`) and `data/processed/finbert_sentences.csv` (7,939 sentences, with doc_id, seg_id, para_id, words, pieces, truncated, the three probabilities, label and text).

| doc_id | sentences | truncated | pos_minus_neg | share positive | share negative | share neutral |
|---|---|---|---|---|---|---|
| mp_2067_68 | 840 | 0 | 0.1371 | 0.2310 | 0.1226 | 0.6464 |
| mp_2069_70 | 679 | 0 | 0.2156 | 0.2828 | 0.0913 | 0.6259 |
| mp_2070_71 | 574 | 0 | 0.1907 | 0.2422 | 0.0679 | 0.6899 |
| mp_2071_72 | 609 | 0 | 0.1835 | 0.2315 | 0.0805 | 0.6880 |
| mp_2072_73 | 580 | 0 | 0.1794 | 0.2328 | 0.0914 | 0.6759 |
| mp_2073_74 | 588 | 0 | 0.1717 | 0.1905 | 0.0578 | 0.7517 |
| mp_2074_75 | 626 | 0 | 0.1764 | 0.2029 | 0.0463 | 0.7508 |
| mp_2075_76 | 374 | 0 | 0.0884 | 0.1524 | 0.0695 | 0.7781 |
| mp_2076_77 | 346 | 0 | 0.1234 | 0.1445 | 0.0549 | 0.8006 |
| mp_2077_78 | 444 | 0 | 0.1564 | 0.2342 | 0.0991 | 0.6667 |
| mp_2078_79 | 699 | 0 | 0.1670 | 0.1989 | 0.0558 | 0.7454 |
| mp_2079_80 | 585 | 0 | 0.1192 | 0.1795 | 0.0838 | 0.7368 |
| mp_2080_81 | 289 | 1 | 0.1469 | 0.3287 | 0.2145 | 0.4567 |
| mp_2081_82 | 376 | 0 | 0.1815 | 0.2793 | 0.1011 | 0.6197 |
| mp_2082_83 | 330 | 1 | 0.2265 | 0.3182 | 0.1061 | 0.5758 |

- **Coverage:** 15 documents and 7,939 sentences, all scored in 302.4 s on a CPU with 8 logical cores (about 26 sentences a second).
- **Left out, not segmented:** mp_2066_67 and mp_2068_69.
- **Words:** 166,597 in total, the same as the LM run, and equal to the LM `total_words` for every document.
- **Labels over all sentences:**
  - neutral 5,458 (68.7%)
  - positive 1,800 (22.7%)
  - negative 681 (8.6%)
- **Mean probabilities per sentence:** P(positive) 0.2535 and P(negative) 0.1050.
- **Document scores:**
  - `pos_minus_neg` is positive in every document, from 0.0884 (mp_2075_76) to 0.2265 (mp_2082_83).
  - The unweighted sentence mean is lower in every document (0.0903 to 0.1987), so longer sentences lean further positive.
- **Cache check:** a rerun at 08:53:36 read all 15 documents from the cache, scored none and took 0.5 s. It rewrote both CSVs from the cache, and the sha256 above is of that rewrite; the first run's files were not kept for a byte comparison.
- **Batch-size check:** the scratchpad script `finbert_batch_check.py` scored mp_2080_81 again at batch size 1 and compared the result with the cached batch-16 run. The largest difference in any probability was 1.79e-06, and no label changed. Batch size changes results only by floating-point rounding. It stays in the cache key anyway, so a cached result always comes from identical settings.

## Diagnostics (read after the run; nothing was changed)

1. **Two truncated inputs, both front matter.** Seg 2 of mp_2080_81 (140 words, 2,415 pieces) and seg 3 of mp_2082_83 (156 words, 2,598 pieces) each contain:
   - the governor's name and the date
   - NRB's address, phone and website
   - a table of contents whose dot leaders become hundreds of word pieces

   Both are labelled neutral, and their 140 and 156 words count in their documents' weighted means. This is the known open segmentation issue: front matter and headings of 5 or more words count as prose (open item 3, accepted as a stated limitation before R1).
2. **25 sentences exceed 200 word pieces.** The median is 25 pieces and the 75th percentile is 35.
3. **What the labels pick up, from a random sample of six positive and six negative sentences** (`random_state=1`, read only):
   - **Positive:** policy provisions and expected benefits, such as "will be managed to support the expansion of the economy", "is expected to promote remittances", and "the policy provision is continued".
   - **Negative:** reports of falls and contractions, such as "the NEPSE index plummeted by 36.2 percent" and "decline in export of goods", and also plain level statements, such as "CPI inflation, on y-o-y basis, remained 4.54 percent" (P(negative) 0.58).
   - This fits FinBERT's role as a comparison instrument. It reads good-news or bad-news framing of conditions and provisions, which is not a policy stance. Twelve sentences are an illustration, not a validation.
4. **Old outputs from `main` are still on disk.** `data/processed/mp_2076_77.finbert.json` to `mp_2082_83.finbert.json` are dated 2026-08-20 and come from the earlier pipeline on `main`. They were not read or changed. The new cache uses a different name (`.finbert.cache.json`) in a different folder (`data/interim`), so the two cannot be confused.

## Decision

The scores stand as produced under the settings above. No setting was changed after the run. FinBERT is reported only as a comparison instrument, next to the lexicon stance intensities and the LM uncertainty proportions. It is never presented as a measure of either construct.

## Caveats

- **Held-out documents were scored, including lexicon_test.** FinBERT is inference only, with nothing derived or tuned, so this is not an iteration on held-out documents. The once-only rule in AGENTS.md section 6 applies to the stance lexicon. The batch-size check scored mp_2080_81 (a lexicon_test document) a second time with FinBERT, for the same reason. No lexicon code ran.
- **Segmentation limitation:** front matter, headings and table rows counted as prose are scored and weighted. The two truncated front-matter segments are the extreme case.
- **Out of domain:** FinBERT was fine-tuned on English financial news (Financial PhraseBank). NRB statements are central-bank policy documents, not news, so the label scale is the model's own, not calibrated to this corpus.
- **Model provenance:** the pinned commit is the one in the local Hugging Face cache, downloaded 2026-08-20. Its date on the Hub was not checked.
- **Reproducibility:** the probabilities depend on the torch and transformers versions, which are in the cache key. The shared `.venv` can change versions after a `uv sync` on `main`, and the next run would then score again.
