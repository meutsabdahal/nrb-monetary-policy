.PHONY: install registry extract decode-audit translate score stance-audit align validate all test clean

# Prefer this checkout's virtualenv, then python3, then python. Override with
# `make PYTHON=/path/to/python <target>`. Bare `python` does not exist on many
# systems, so it must not be the default.
PYTHON ?= $(shell test -x .venv/bin/python && echo .venv/bin/python \
	|| command -v python3 || command -v python)

install:
	$(PYTHON) -m pip install -e .
	$(PYTHON) -c "import nltk; nltk.download('punkt', quiet=True); nltk.download('punkt_tab', quiet=True)"

registry:
	$(PYTHON) scripts/01_build_registry.py

extract:
	$(PYTHON) scripts/02_extract_text.py

# Evidence for the legacy-font decoder: mapping coverage plus agreement with
# Tesseract `nep` OCR on sampled pages. Needs system tesseract + poppler.
decode-audit:
	$(PYTHON) scripts/02b_audit_legacy_decoding.py

translate:
	$(PYTHON) scripts/03_translate.py

score:
	$(PYTHON) scripts/04_score_measures.py

align:
	$(PYTHON) scripts/05_align_sentences.py

# Evidence for revising the stance lexicon: per-term MT vs NRB-English hit
# counts plus the aligned counterpart sentences. Needs stages 04 and 05.
stance-audit:
	$(PYTHON) scripts/04b_audit_stance_lexicon.py

validate:
	$(PYTHON) scripts/06_validate.py

# Full validation gate, in order
all: registry extract translate score align validate

test:
	$(PYTHON) -m pytest -q

# Derived artefacts only; never data/raw, data/lexicons or data/stance_lexicon.
clean:
	rm -rf data/interim data/processed
	rm -f reports/*.png reports/*.json reports/*.csv reports/*.md
