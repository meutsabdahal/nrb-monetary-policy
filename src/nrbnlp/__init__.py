"""nrbnlp: validation pipeline for NRB monetary-policy NLP.

This package implements the POST-2019 bilingual validation gate: it translates
the authoritative Devanagari statements with IndicTrans2, scores both the
machine translation and NRB's unofficial English with the same measurement
stack (Loughran-McDonald, hawkish-dovish index, FinBERT), and quantifies their
agreement. The gate result decides whether the pre-2019 corpus may be
translated and folded into the 2010-2024 longitudinal analysis.
"""

__version__ = "0.1.0"
