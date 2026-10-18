"""Score each statement's prose segments with the Loughran-McDonald word lists.

Per segmented document: total words, the count and proportion of words in each of the
Uncertainty, Strong_Modal, Weak_Modal, Negative, Positive, Litigious and Constraining
lists, and modal confidence, strong / (strong + weak). Only prose segments are scored
and no stopword is removed. Saves the table to lm.path. Statements marked unavailable
in the registry are skipped and named once.
"""

import argparse
import hashlib
import sys
from pathlib import Path

import pandas as pd

from nrbnlp.config import load_config
from nrbnlp.lm_scoring import load_dictionary, score
from nrbnlp.registry import read_registry, unavailable_line, unavailable_statements

SHOWN = (
    "doc_id",
    "total_words",
    "uncertainty_prop",
    "strong_modal_count",
    "weak_modal_count",
    "modal_confidence",
    "negative_prop",
    "positive_prop",
    "litigious_prop",
    "constraining_prop",
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", type=Path, default=Path("config/config.yaml"))
    args = parser.parse_args()

    config = load_config(args.config)
    settings = config.values["lm"]
    interim = config.path(config.values["paths"]["interim"])
    segments_name = config.values["segmentation"]["segments_name"]
    dictionary_path = config.path(settings["dictionary"])
    if not dictionary_path.is_file():
        print(
            f"missing {settings['dictionary']}: the Loughran-McDonald Master Dictionary is "
            "licensed, download it separately",
            file=sys.stderr,
        )
        return 1
    dictionary = load_dictionary(dictionary_path)
    _, registry = read_registry(config.path(config.values["registry"]["path"]))
    unavailable = unavailable_statements(registry)

    rows, missing = [], []
    for entry in registry:
        if entry["doc_id"] in unavailable:
            continue
        path = interim / segments_name.format(doc_id=entry["doc_id"])
        if not path.is_file():
            missing.append(entry["doc_id"])
            continue
        segments = pd.read_parquet(path, columns=["text", "is_prose"])
        prose = segments.loc[segments["is_prose"], "text"]
        rows.append(
            {
                "doc_id": entry["doc_id"],
                "fy_bs": entry["fy_bs"],
                "fy_gregorian": entry["fy_gregorian"],
                "prose_segments": len(prose),
                **score(prose, dictionary),
            }
        )
    if not rows:
        print("no segmented documents to score", file=sys.stderr)
        return 1

    table = pd.DataFrame(rows)
    out = config.path(settings["path"])
    out.parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(out, index=False, lineterminator="\n")

    digest = hashlib.sha256(dictionary_path.read_bytes()).hexdigest()[:12]
    print(f"config {config.digest()}")
    print(f"dictionary {settings['dictionary']} (sha256 {digest})")
    print("words per list: " + ", ".join(f"{c} {len(w)}" for c, w in dictionary.items()))
    print(table[list(SHOWN)].to_string(index=False, float_format="{:.4f}".format))
    if unavailable:
        print(unavailable_line(unavailable))
    if missing:
        print(f"not segmented, left out: {', '.join(missing)}")
    print(f"wrote {settings['path']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
