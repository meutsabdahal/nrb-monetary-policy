#!/usr/bin/env python
"""Stage 01: build the corpus registry from config.

Run after placing PDFs in data/raw/en and data/raw/ne as <doc_id>.pdf.
Then open the CSV and fill governor / policy_rate / rate_direction from
verified NRB sources before Stage 06.
"""

from nrbnlp.config import load_config
from nrbnlp.registry import build_registry, save_registry


def main():
    cfg = load_config()
    df = build_registry(cfg)
    out = save_registry(df, cfg)
    print(f"Registry written: {out}")
    print(df[["doc_id", "en_available", "ne_available"]].to_string(index=False))
    missing = df[(~df.en_available) | (~df.ne_available)]
    if len(missing):
        print("\nWARNING: missing PDFs for:")
        print(missing[["doc_id", "en_available", "ne_available"]].to_string(index=False))


if __name__ == "__main__":
    main()
