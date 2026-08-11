from collections import Counter

import pandas as pd

from nrbnlp.config import load_config
from nrbnlp.extraction import extract_pdf_text, audit_devanagari, audit_to_dict
from nrbnlp.preprocessing import clean_text
from nrbnlp.registry import load_registry


def main():
    cfg = load_config()
    reg = load_registry(cfg)
    interim = cfg.path("interim")
    interim.mkdir(parents=True, exist_ok=True)

    audits = []
    for _, row in reg.iterrows():
        doc_id = row["doc_id"]

        if row["en_available"] in ("True", True):
            en = clean_text(extract_pdf_text(row["pdf_path_en"]))
            (interim / f"{doc_id}.en.txt").write_text(en, encoding="utf-8")

        if row["ne_available"] in ("True", True):
            # The Nepali PDFs are typeset in legacy 8-bit fonts; extract_pdf_text
            # decodes them and reports any codepoint outside the mapping table.
            unmapped = Counter()
            ne_raw = extract_pdf_text(row["pdf_path_ne"], unmapped=unmapped)
            ne = clean_text(ne_raw)
            (interim / f"{doc_id}.ne.txt").write_text(ne, encoding="utf-8")
            a = audit_devanagari(doc_id, ne, cfg, unmapped)
            audits.append(audit_to_dict(a))
            flag = "OK " if a.passed else "FAIL"
            print(f"[{flag}] {doc_id}: deva={a.devanagari_ratio:.2f} "
                  f"repl={a.replacement_ratio:.4f} unmapped={a.unmapped_chars} {a.reason}")

    audit_df = pd.DataFrame(audits)
    out = cfg.path("reports") / "extraction_audit.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    audit_df.to_csv(out, index=False)
    print(f"\nAudit written: {out}")
    if len(audit_df) and not audit_df["passed"].all():
        print("Some documents failed the Devanagari audit; OCR them before Stage 03.")


if __name__ == "__main__":
    main()
