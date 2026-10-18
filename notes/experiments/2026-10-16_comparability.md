# Comparability across years

- **Date:** 2026-10-16 (run at 11:14:38 +0545)
- **Question:** Are the statements comparable in length across years, and which carry the "unofficial translation" note?
- **Config hash:** `41f689b38a47`. `comparability.min_share_of_median: 0.5`, note phrase "unofficial translation" (ignoring case). Length is measured in words: whitespace tokens across all segments. That measure was chosen before the run.

## Command

```
uv run python scripts/05_comparability.py
```

## Result

Saved to `reports/comparability.csv`.

| doc_id | FY (Gregorian) | words | pages | prose segments | translation note | words / median |
|---|---|---|---|---|---|---|
| mp_2067_68 | 2010/11 | 26389 | 64 | 840 | yes | 1.584 |
| mp_2069_70 | 2012/13 | 22654 | 60 | 679 | yes | 1.360 |
| mp_2070_71 | 2013/14 | 15506 | 48 | 574 | yes | 0.931 |
| mp_2071_72 | 2014/15 | 16656 | 51 | 609 | yes | 1.000 |
| mp_2072_73 | 2015/16 | 16592 | 45 | 580 | yes | 0.996 |
| mp_2073_74 | 2016/17 | 16847 | 48 | 588 | yes | 1.011 |
| mp_2074_75 | 2017/18 | 17439 | 50 | 626 | yes | 1.047 |
| mp_2075_76 | 2018/19 | 12222 | 41 | 374 | yes | 0.734 |
| mp_2076_77 | 2019/20 | 11422 | 41 | 346 | yes | 0.686 |
| mp_2077_78 | 2020/21 | 13869 | 52 | 444 | yes | 0.833 |
| mp_2078_79 | 2021/22 | 19793 | 74 | 699 | yes | 1.188 |
| mp_2079_80 | 2022/23 | 27073 | 67 | 585 | yes | 1.625 |
| mp_2080_81 | 2023/24 | 11907 | 66 | 289 | yes | 0.715 |
| mp_2081_82 | 2024/25 | 10202 | 57 | 376 | no | 0.613 |
| mp_2082_83 | 2025/26 | 17185 | 57 | 330 | yes | 1.032 |

- Median 16,656 words; threshold 8,328. **No document is flagged.** The shortest is mp_2081_82 at 0.613 of the median.
- The note appears in 14 of 15 statements, on the first page or in running headers ("Unofficial Translation of Monetary Policy for Fiscal Year ..."). It does not appear in the extracted text of mp_2081_82.
- Left out, not segmented: mp_2066_67, mp_2068_69.

## Decision

No statement is excluded for length. The result depends on the length measure, so it is raised with the user (first caveat).

## Caveats

1. **Sensitivity to the length measure.** Measured in prose segments instead of words, the median is 580 and mp_2080_81 has 289, which is 0.498 of it, just under half. Words count debris too, so documents with many table pages look longer by words: mp_2079_80 is the longest by words (1.625) but only mid-range by prose segments.
2. The note check reads the extracted text only. Its absence from mp_2081_82 does not show that statement is an official translation; the note may be missing from the text layer or worded differently.
3. Lengths include the open issues of the segmentation (front matter and headings counted as prose; 25 rotated pages in mp_2080_81 and 4 pages without a text layer).
