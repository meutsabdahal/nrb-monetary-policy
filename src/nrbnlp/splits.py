"""Lexicon split: which statements may shape the stance lexicon and which test it.

Every statement from splits.test_from_fy on goes to lexicon_test, together with
splits.holdout_draws statements drawn at random, with splits.holdout_seed, from the
earlier years. The remaining earlier statements form lexicon_dev. The split is drawn
once and then fixed in config/config.yaml.

The lexicon was derived on splits.lexicon_derivation_docs: the lexicon_dev statements
available before the freeze. Lexicon derivation and its checks read only that pinned
list, so a statement that joins lexicon_dev later never enters them.
"""

import random
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from nrbnlp.registry import RATE_COLUMNS, doc_id_for, parse_fy


@dataclass(frozen=True)
class Split:
    lexicon_dev: list[str]
    lexicon_test: list[str]
    drawn: list[str]


def draw_split(first_fy: str, last_fy: str, test_from_fy: str, draws: int, seed: int) -> Split:
    """Draw the split. The same arguments always give the same split."""
    first, last, boundary = parse_fy(first_fy), parse_fy(last_fy), parse_fy(test_from_fy)
    if not first < boundary <= last:
        raise ValueError(f"test_from_fy {test_from_fy} must fall after {first_fy}, up to {last_fy}")
    earlier = [doc_id_for(year) for year in range(first, boundary)]
    later = [doc_id_for(year) for year in range(boundary, last + 1)]
    # Sample from the chronological list; doc ids sort chronologically.
    drawn = sorted(random.Random(seed).sample(earlier, draws))
    return Split(
        lexicon_dev=[doc_id for doc_id in earlier if doc_id not in drawn],
        lexicon_test=sorted(drawn + later),
        drawn=drawn,
    )


class LeakageError(RuntimeError):
    """Lexicon derivation was handed data it must never see."""


def derivation_docs(splits: Mapping[str, Any]) -> list[str]:
    """splits.lexicon_derivation_docs, the pinned derivation set, checked against lexicon_dev.

    Raises LeakageError if it lists a document outside lexicon_dev, and ValueError if it
    lists one twice.
    """
    docs = list(splits["lexicon_derivation_docs"])
    outside = sorted(set(docs) - set(splits["lexicon_dev"]))
    if outside:
        raise LeakageError(f"lexicon_derivation_docs lists documents not in lexicon_dev: {outside}")
    if len(set(docs)) != len(docs):
        raise ValueError("lexicon_derivation_docs lists a document twice")
    return docs


def guard_lexicon_inputs(
    doc_ids: Iterable[str], splits: Mapping[str, Any], columns: Iterable[str] = ()
) -> None:
    """Raise LeakageError unless lexicon derivation sees only lexicon_dev documents.

    Every lexicon-derivation function must call this before reading anything, with the
    documents it will read and the column names of any table it is given. It rejects
    lexicon_test documents, documents missing from lexicon_dev, and the registry's
    rate columns.
    """
    doc_ids = set(doc_ids)
    leaked = sorted(doc_ids & set(splits["lexicon_test"]))
    if leaked:
        raise LeakageError(f"lexicon_test documents handed to lexicon derivation: {leaked}")
    unlisted = sorted(doc_ids - set(splits["lexicon_dev"]))
    if unlisted:
        raise LeakageError(f"documents not in lexicon_dev handed to lexicon derivation: {unlisted}")
    rate = sorted(set(columns) & set(RATE_COLUMNS))
    if rate:
        raise LeakageError(f"registry rate columns handed to lexicon derivation: {rate}")
