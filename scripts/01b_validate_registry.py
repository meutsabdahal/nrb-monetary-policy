"""Validate the corpus registry before any step relies on it.

Lists every problem and exits with status 1 if there is any: a blank required cell,
a missing or unknown rate_type, a rate_direction that disagrees with the sign of
rate_change_bp, or a PDF path with no file behind it. A statement marked unavailable
(pdf_status) needs a pdf_status_reason; its PDFs, pages and policy facts may be blank,
and its PDF paths are not checked.
"""

import argparse
import sys
from collections import Counter
from pathlib import Path

from nrbnlp.config import load_config
from nrbnlp.registry import (
    read_registry,
    unavailable_line,
    unavailable_statements,
    validate_registry,
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", type=Path, default=Path("config/config.yaml"))
    args = parser.parse_args()

    config = load_config(args.config)
    settings = config.values["registry"]
    path = config.path(settings["path"])
    if not path.is_file():
        print(f"{settings['path']} not found. Run scripts/01_registry.py first.", file=sys.stderr)
        return 1

    fieldnames, rows = read_registry(path)
    issues = validate_registry(fieldnames, rows, config.root, settings["required"])

    print(f"config {config.digest()}")
    print(f"checked {settings['path']}: {len(rows)} rows")
    unavailable = unavailable_statements(rows)
    if unavailable:
        print(unavailable_line(unavailable))
    for issue in issues:
        print(issue)
    if not issues:
        print("OK")
        return 0

    print(f"FAIL: {len(issues)} problems")
    for column, count in sorted(Counter(issue.column for issue in issues).items()):
        print(f"  {column}: {count}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
