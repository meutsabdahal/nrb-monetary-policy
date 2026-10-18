"""Compare statements across years: length, pages, prose and translation status.

Per segmented document: words, pages, prose segments, and whether the "unofficial
translation" note appears in its extracted text. Flags any document whose word count
is below comparability.min_share_of_median of the corpus median, and saves the table
to comparability.path. Statements marked unavailable in the registry are skipped and
named once.
"""

import argparse
import sys
from pathlib import Path

import pandas as pd

from nrbnlp.config import load_config
from nrbnlp.corpus_stats import below_share_of_median, document_stats, has_note
from nrbnlp.registry import read_registry, unavailable_line, unavailable_statements


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", type=Path, default=Path("config/config.yaml"))
    args = parser.parse_args()

    config = load_config(args.config)
    settings = config.values["comparability"]
    interim = config.path(config.values["paths"]["interim"])
    text_name = config.values["extraction"]["text_name"]
    _, registry = read_registry(config.path(config.values["registry"]["path"]))
    unavailable = unavailable_statements(registry)

    rows, missing = [], []
    for entry in registry:
        if entry["doc_id"] in unavailable:
            continue
        stats = document_stats(config, entry["doc_id"])
        if stats is None:
            missing.append(entry["doc_id"])
            continue
        text = (interim / text_name.format(doc_id=entry["doc_id"])).read_text(encoding="utf-8")
        rows.append(
            {
                "doc_id": entry["doc_id"],
                "fy_bs": entry["fy_bs"],
                "fy_gregorian": entry["fy_gregorian"],
                "words": stats["words"],
                "pages": stats["pages"],
                "prose_segments": stats["prose"],
                "unofficial_translation": has_note(text, settings["translation_note"]),
            }
        )

    share = settings["min_share_of_median"]
    median, short = below_share_of_median({r["doc_id"]: r["words"] for r in rows}, share)
    for row in rows:
        row["words_share_of_median"] = round(row["words"] / median, 3)
        row["below_share_of_median"] = row["doc_id"] in short

    table = pd.DataFrame(rows)
    out = config.path(settings["path"])
    out.parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(out, index=False, lineterminator="\n")

    print(f"config {config.digest()}")
    print(table.to_string(index=False))
    print(f"median words {median:g}; flag below {share:g} of it ({share * median:g} words)")
    print(f"flagged: {', '.join(sorted(short)) or 'none'}")
    if unavailable:
        print(unavailable_line(unavailable))
    if missing:
        print(f"not segmented, left out: {', '.join(missing)}")
    print(f"wrote {settings['path']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
