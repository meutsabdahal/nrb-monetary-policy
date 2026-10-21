.PHONY: install test lint all document-scope mt-check may-check r6-purity oos-summary

# The interpreter that runs each pipeline script. Override it to use an existing
# environment, for example: make all PY="env PYTHONPATH=src /path/to/.venv/bin/python"
PY ?= uv run python

install:
	uv sync --all-groups

test:
	uv run pytest

lint:
	uv run ruff check .
	uv run ruff format --check .

# Every pipeline script in order, except the translation check (make mt-check), which
# is dropped from the thesis, and the LM "may" check (make may-check) and R6 purity
# (make r6-purity), which wait for the user's judgements. The document scope (make
# document-scope) runs before 14, whose table shows it beside the body. make stops at
# the first one that fails.
all:
	$(PY) scripts/01_registry.py --keep-existing
	$(PY) scripts/01b_validate_registry.py
	$(PY) scripts/02_extract.py
	$(PY) scripts/02_splits.py
	$(PY) scripts/03_segment.py
	$(PY) scripts/03b_headings.py
	$(PY) scripts/03c_body_scope.py
	$(PY) scripts/04_baseline.py
	$(PY) scripts/05_comparability.py
	$(PY) scripts/06_score_lm.py
	$(PY) scripts/06c_lm_word_shares.py
	$(PY) scripts/07_derive_lexicon.py
	$(PY) scripts/07b_audit.py
	$(PY) scripts/08_score_finbert.py
	$(PY) scripts/09_stance_oos.py
	$(PY) scripts/09c_rq2_funnel.py
	$(PY) scripts/10_h1.py
	$(PY) scripts/11_h2.py
	$(PY) scripts/11b_h2_excluding_risk.py
	$(PY) scripts/11c_h2_exploratory.py
	$(PY) scripts/12_agreement.py
	$(MAKE) document-scope
	$(PY) scripts/14_sensitivity.py
	$(PY) scripts/15_thesis_outputs.py

# The step 4.2 check (decision 7): 06, 08, 09, 10 and 11 again with scoring_scope
# document, from a copy of config/config.yaml that differs in that line only. The copy
# is written here and git-ignored; config/config.yaml stays the single source. The
# outputs are named for the scope (_document), so no body output is replaced.
DOCUMENT_CONFIG = config/document_scope.yaml

document-scope:
	sed 's/^scoring_scope: body$$/scoring_scope: document/' config/config.yaml > $(DOCUMENT_CONFIG)
	grep -q '^scoring_scope: document$$' $(DOCUMENT_CONFIG)
	$(PY) scripts/06_score_lm.py --config $(DOCUMENT_CONFIG)
	$(PY) scripts/08_score_finbert.py --config $(DOCUMENT_CONFIG)
	$(PY) scripts/09_stance_oos.py --config $(DOCUMENT_CONFIG)
	$(PY) scripts/10_h1.py --config $(DOCUMENT_CONFIG)
	$(PY) scripts/11_h2.py --config $(DOCUMENT_CONFIG)

# The translation check on its own. Its PDFs are in the legacy Preeti font, so it stops
# at the Devanagari audit.
mt-check:
	$(PY) scripts/13_mt_check.py

# The check of the LM month rule for "may": the first run writes the sample for the
# user to judge, and a run after the judgements are filled prints precision and recall.
may-check:
	$(PY) scripts/06b_lm_may_check.py

# R6 purity from the judged worksheet (07b writes it, the user fills its judgements).
r6-purity:
	$(PY) scripts/07c_r6_purity.py

# The stance summary rewritten from the saved table, scoring nothing. 09 writes it on
# every run; this is for a change to the summary alone.
oos-summary:
	$(PY) scripts/09b_stance_oos_summary.py
