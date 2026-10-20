# The four held-out lower-case "may", judged (step 8.12, part A)

- **Date:** 2026-10-20. The scan ran and the user judged the four cases, after step 8.10 was logged (`2026-10-20_stance-oos-heldout.md`).
- **Question:**
  - Limitation 14 names four lower-case "may" in lexicon_test body prose that the digit condition would take for the month, if `digits_for_lower_case` were true.
  - The current rule counts them as modals. Is each one the modal verb, and so counted correctly?
- **Config hash:** `5e80cc3a207a`.
- **Command:** a read-only scan, run with `uv run python -` on the segments. It applied `nrbnlp.lm_scoring.month_reasons` twice to every prose segment of all 17 statements, in either scope:
  - once with the configured rule;
  - once with the same rule but `digits_for_lower_case: true`.

  It listed every word that only the second calls the month. Nothing was written, and no rule or setting changed.

## Result

The scan finds 6 such words. 4 are the held-out cases of limitation 14, all in the body. The other 2 are lexicon_dev:
- mp_2075_76, segment 117, body: case 2 of `2026-10-19_lm-fixes.md`, already judged;
- mp_2070_71, segment 2037: not in the body.

mp_2066_67 and mp_2068_69 hold none. "MAY" is in Uncertainty and Weak_Modal (positive years), so under the current rule each of the four counts once in each list.

| # | statement | segment | sentence | user's judgement | counted correctly |
|---|---|---|---|---|---|
| 1 | mp_2077_78 | 30 | The health as well as economic crises emanated from the COVID-19 may give rise to poverty, unemployment and income inequality. | modal verb | yes |
| 2 | mp_2077_78 | 362 | License of the PSPs that fail to make at least three hundred thousand customers and at least six hundred thousand monthly average transactions by mid-July 2021 may be revoked. | modal verb | yes |
| 3 | mp_2080_81 | 203 | An NRB study shows that inflation higher than 6.5 percent may negatively affect economic growth in Nepal. | modal verb | yes |
| 4 | mp_2081_82 | 204 | Although the proposed net domestic borrowing in 2024/25 may not exert pressure to the interest rates when ample liquidity in the banking system avails, it requires the productive use of the public debt. | modal verb | yes |

**All four are counted correctly.** No Uncertainty or Weak_Modal count of mp_2077_78, mp_2080_81 or mp_2081_82 is too high, and the H2 figures of `2026-10-20_h2.md` need no correction for them. mp_2077_78 is a shock statement.

## Decision

- **Limitation 14** is marked resolved, with these judgements. Its number is kept because logs refer to it.
- **Limitation 10** now says that mp_2066_67 and mp_2068_69 are available, and that each kept its drawn split. mp_2068_69 is lexicon_test, so the pre-2019 held-out set is mp_2068_69 and mp_2074_75.
- The month rule is unchanged.

## Caveats

- **What the scan covers.** It checks only the lower-case "may" that the digit condition would change. Other lower-case "may" are modals under every version of the rule. The capitalised cases were checked on lexicon_dev (`2026-10-19_lm-fixes.md`), and the held-out capitalised ones were not read.
- **These sentences are held-out text.** They were read only for LM's month rule, after step 8.10 was logged. The stance lexicon is frozen and does not depend on them.
