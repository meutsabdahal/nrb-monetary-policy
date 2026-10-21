# Branch cutover: the English-primary rewrite becomes main

- **Date:** 2026-10-21, checked at 09:15 +0545.
- **Question:** What do `main`, the archived branch and the tags point to after the cutover?
- **Config hash:** `f07c3135d4d4` (body), unchanged by the cutover. Lexicon sha256 `40b1dd07b762` (frozen).
- **Command:** the user made the cutover. It was then checked with `git fetch --all --tags`, `git branch -a`, `git rev-parse` of each branch and tag, `git ls-remote --tags origin` and `git merge-base --is-ancestor`.

## Result

| | before | after |
|---|---|---|
| English-primary rewrite | branch `rewrite/english-primary` | branch `main` |
| earlier pipeline (MT-primary) | branch `main` | branch `archive/mt-primary-branch` |

- **Head commit of `main`:** `b4d4ee8` ("docs(figures): document the thesis figure style, the two new figures and the funnel"). It is the last commit pushed to `rewrite/english-primary`, and `origin/main` is the same commit.
- **Head commit of `archive/mt-primary-branch`:** `23ee2dc` (2026-08-20, "feat(score): report hawkish and dovish intensities separately"). It is the head of the old `main`.
- **Tags**, both lightweight and both on `origin`:
  - **`archive/mt-primary`:** points to `23ee2dc`, the head of `archive/mt-primary-branch`.
  - **`lexicon-v1-frozen`:** points to `fc8ca44` (2026-10-19, "feat(lexicon): freeze the stance lexicon after the final r6 check"), the lexicon freeze on the rewrite, now in the history of `main`.
- **References updated:**
  - The README and `docs/` named no branch.
  - Two experiment logs name `rewrite/english-primary` in the clone commands they record: `2026-10-18_make-all.md` and `2026-10-20_clean-rerun.md`. These commands ran under that name, so they are kept as run, with a note that the branch is now `main`.

## Decision

`main` is the English-primary rewrite. New work goes on `main`; the earlier pipeline stays on `archive/mt-primary-branch`, and the tag `archive/mt-primary` marks it.

## Caveats

- **Commits before the cutover:** their messages, and the experiment logs before this one, call the branch `rewrite/english-primary`. Commit history is not rewritten.
- **Old clones:** a clone made before the cutover still tracks `rewrite/english-primary` until it is pointed at `main`.
