"""Generate the corpus registry CSV from config/config.yaml.

Fills doc_id, fy_bs, fy_gregorian, en_pdf and ne_pdf only. Every policy fact is left
blank, to be entered by hand from NRB sources. An existing registry is never replaced
unless --overwrite is given, because it may hold hand-entered values. With
--keep-existing an existing registry is kept and the script succeeds, as `make all`
needs.
"""

import argparse
import sys
from pathlib import Path

from nrbnlp.config import load_config
from nrbnlp.registry import build_rows, write_registry


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", type=Path, default=Path("config/config.yaml"))
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="replace an existing registry, discarding any hand-entered values",
    )
    parser.add_argument(
        "--keep-existing",
        action="store_true",
        help="keep an existing registry untouched and exit successfully",
    )
    args = parser.parse_args()

    config = load_config(args.config)
    corpus, paths, settings = (config.values[k] for k in ("corpus", "paths", "registry"))
    rows = build_rows(
        corpus["first_fy"],
        corpus["last_fy"],
        paths["raw_en"],
        paths["raw_ne"],
        settings["pdf_name"],
    )
    try:
        write_registry(rows, config.path(settings["path"]), overwrite=args.overwrite)
    except FileExistsError:
        if args.keep_existing:
            print(f"config {config.digest()}")
            print(f"{settings['path']} exists and is kept unchanged")
            return 0
        print(
            f"{settings['path']} already exists and may hold hand-entered values. "
            "Not replaced. Use --overwrite to discard it.",
            file=sys.stderr,
        )
        return 1

    print(f"config {config.digest()}")
    print(f"wrote {settings['path']}: {len(rows)} rows, {rows[0]['fy_bs']} to {rows[-1]['fy_bs']}")
    for column in ("en_pdf", "ne_pdf"):
        found = sum(config.path(row[column]).is_file() for row in rows)
        print(f"{column}: {found} of {len(rows)} files present")
    return 0


if __name__ == "__main__":
    sys.exit(main())
