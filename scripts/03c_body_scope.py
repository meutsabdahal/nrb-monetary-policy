"""Report each statement's prose segments, body segments and body share (decision 7).

The body is nrbnlp.scope.in_scope(segments, "body"): prose segments in a numbered
paragraph inside the statement body, without headings, from the section labels of the
segmentation. Writes segmentation.body_scope_report, one row per segmented statement.
Segmentation itself is never changed. Statements marked unavailable in the registry are
skipped and named once.
"""

import argparse
import sys
from pathlib import Path

import pandas as pd

from nrbnlp.config import load_config
from nrbnlp.registry import read_registry, unavailable_line, unavailable_statements
from nrbnlp.scope import SCOPE_COLUMNS, in_scope


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", type=Path, default=Path("config/config.yaml"))
    args = parser.parse_args()

    config = load_config(args.config)
    settings = config.values["segmentation"]
    interim = config.path(config.values["paths"]["interim"])
    _, registry = read_registry(config.path(config.values["registry"]["path"]))
    unavailable = unavailable_statements(registry)

    rows, missing = [], []
    for entry in registry:
        doc_id = entry["doc_id"]
        if doc_id in unavailable:
            continue
        path = interim / settings["segments_name"].format(doc_id=doc_id)
        if not path.is_file():
            missing.append(doc_id)
            continue
        segments = pd.read_parquet(path, columns=SCOPE_COLUMNS)
        prose = int(segments["is_prose"].sum())
        body = int(in_scope(segments, "body").sum())
        rows.append(
            {
                "doc_id": doc_id,
                "fy_bs": entry["fy_bs"],
                "prose_segments": prose,
                "body_segments": body,
                "body_share": round(body / prose, 4) if prose else float("nan"),
            }
        )
    if not rows:
        print("no segmented documents", file=sys.stderr)
        return 1

    table = pd.DataFrame(rows)
    out = config.path(settings["body_scope_report"])
    out.parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(out, index=False, lineterminator="\n")

    print(f"config {config.digest()}")
    print(table.to_string(index=False))
    total_prose, total_body = table["prose_segments"].sum(), table["body_segments"].sum()
    print(
        f"all statements: {total_body} of {total_prose} prose segments in the body "
        f"({total_body / total_prose:.3f}); share from {table['body_share'].min():.3f} "
        f"to {table['body_share'].max():.3f}"
    )
    if unavailable:
        print(unavailable_line(unavailable))
    if missing:
        print(f"not segmented, left out: {', '.join(missing)}")
    print(f"wrote {settings['body_scope_report']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
