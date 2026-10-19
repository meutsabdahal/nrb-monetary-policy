"""Tests for the Nepali side and the translation check: the Devanagari audit, sentence
splitting, translation batching with fakes, the comparison statistics and the script,
on synthetic text only. No test downloads or loads IndicTrans2 or FinBERT."""

import importlib.util
import math
import sys
from pathlib import Path

import pandas as pd
import pytest
import yaml

from nrbnlp import finbert as finbert_module
from nrbnlp import lm_scoring, stance
from nrbnlp.extraction import PAGE_BREAK
from nrbnlp.mt_check import RANK_NOTE, compare, summary_markdown
from nrbnlp.registry import COLUMNS, write_registry
from nrbnlp.translation import (
    audit_problems,
    cache_key,
    devanagari_audit,
    english_text,
    nepali_paragraphs,
    translate,
)
from test_lm_scoring import LM_RULES
from test_stance import SETTINGS as STANCE_SETTINGS
from test_stance import TERMS

REPLACEMENT = chr(0xFFFD)
UNICODE = "नेपाल राष्ट्र बैंकले मौद्रिक नीति सार्वजनिक गर्‍यो।"
LEGACY = "g]kfn /fi6« a}+sn] df}lb|s gLlt ;fj{hlgs u¥of] ."  # a legacy font, read as Latin


# The audit


def test_unicode_nepali_is_all_devanagari():
    audit = devanagari_audit(UNICODE, 0.8)
    assert audit["devanagari_share"] == 1.0 and audit["replacement_characters"] == 0
    assert audit_problems(audit, 0.8, 0.001) == []


def test_legacy_font_text_is_not_devanagari():
    audit = devanagari_audit(LEGACY, 0.8)
    assert audit["devanagari_share"] == 0.0
    assert audit_problems(audit, 0.8, 0.001) == ["Devanagari share 0.0000 is below 0.8"]


def test_latin_acronyms_lower_the_share():
    audit = devanagari_audit("नेपाल CRR", 0.8)
    devanagari = sum(1 for c in "नेपाल" if c.isalpha() or c in "ेा")
    assert audit["letters_and_marks"] == devanagari + 3
    assert audit["devanagari_share"] == pytest.approx(devanagari / (devanagari + 3))


def test_replacement_characters_include_unmapped_glyphs():
    text = f"नेपाल (cid:12) बैंक (cid:7) {REPLACEMENT}"
    audit = devanagari_audit(text, 0.8)
    assert audit["replacement_characters"] == 3
    non_space = sum(not c.isspace() for c in f"नेपाल {REPLACEMENT} बैंक {REPLACEMENT} {REPLACEMENT}")
    assert audit["replacement_share"] == pytest.approx(3 / non_space)
    assert "replacement share" in audit_problems(audit, 0.8, 0.001)[0]


def test_limits_are_inclusive():
    audit = {"devanagari_share": 0.8, "replacement_share": 0.001}
    assert audit_problems(audit, 0.8, 0.001) == []


def test_page_and_vowel_sign_diagnostics_are_reported():
    text = f"{UNICODE}\n{PAGE_BREAK}{LEGACY}\n{PAGE_BREAK}"
    audit = devanagari_audit(text, 0.8)
    assert (audit["pages"], audit["pages_below_min_share"]) == (2, 1)
    # A vowel sign extracted before its consonant starts a word.
    assert devanagari_audit("िनयम नियम", 0.8)["word_initial_vowel_signs"] == 1
    assert devanagari_audit("नियम", 0.8)["word_initial_vowel_signs"] == 0


# Sentences


def test_nepali_paragraphs_split_on_danda_and_numbered_paragraphs():
    header = "नेपाल राष्ट्र बैंक"
    text = (
        f"{header}\n१. मौद्रिक नीतिले मूल्य स्थिरता कायम गर्ने लक्ष्य राखेको छ। "
        "बैंकले नगद अनुपात यथावत राख्ने निर्णय गरेको छ।\n"
        f"2. कर्जा प्रवाह अघिल्लो वर्षभन्दा बढी भएको देखिन्छ।\n{PAGE_BREAK}"
        f"{header}\nतालिका १\n\n"
        "बाह्य क्षेत्र सन्तुलित रहने अनुमान गरिएको छ।\n"
        f"{PAGE_BREAK}{header}\nकेही छैन।\n{PAGE_BREAK}"
    )
    paragraphs = nepali_paragraphs(text, 5, header_footer_lines=1, min_running_pages=3)
    assert paragraphs == [
        [
            "मौद्रिक नीतिले मूल्य स्थिरता कायम गर्ने लक्ष्य राखेको छ।",
            "बैंकले नगद अनुपात यथावत राख्ने निर्णय गरेको छ।",
        ],
        ["कर्जा प्रवाह अघिल्लो वर्षभन्दा बढी भएको देखिन्छ।"],
        ["बाह्य क्षेत्र सन्तुलित रहने अनुमान गरिएको छ।"],
    ]


def test_english_text_keeps_paragraphs():
    assert english_text([["A b.", "C d."], ["E f."]]) == "A b. C d.\n\nE f.\n"


# Translation, with fakes in place of the model


class FakeProcessor:
    def __init__(self):
        self.calls = []

    def preprocess_batch(self, batch, src_lang, tgt_lang):
        self.calls.append(("pre", src_lang, tgt_lang, list(batch)))
        return [f"<{s}>" for s in batch]

    def postprocess_batch(self, sents, lang):
        self.calls.append(("post", lang, list(sents)))
        return [s.upper() for s in sents]


class FakeTokenizer:
    def __call__(self, batch, **kwargs):
        assert kwargs["max_length"] == 256 and kwargs["truncation"]
        self.batch = list(batch)
        return {"input_ids": list(range(len(batch)))}

    def batch_decode(self, generated, **kwargs):
        return [f"en {self.batch[i]}" for i in generated]


class FakeModel:
    def generate(self, input_ids, num_beams, max_length, use_cache):
        assert num_beams == 5 and max_length == 256
        return input_ids


SETTINGS = {"src_lang": "npi_Deva", "tgt_lang": "eng_Latn", "batch_size": 2,
            "max_length": 256, "num_beams": 5, "model": "m", "revision": "r"}  # fmt: skip


def test_translate_batches_in_order_with_both_languages():
    processor = FakeProcessor()
    out = translate(["क", "ख", "ग"], FakeTokenizer(), FakeModel(), processor, SETTINGS)
    assert out == [{"text": "EN <क>"}, {"text": "EN <ख>"}, {"text": "EN <ग>"}]
    pre = [call for call in processor.calls if call[0] == "pre"]
    assert [call[3] for call in pre] == [["क", "ख"], ["ग"]]
    assert {(call[1], call[2]) for call in pre} == {("npi_Deva", "eng_Latn")}
    assert {call[1] for call in processor.calls if call[0] == "post"} == {"eng_Latn"}


def test_translation_cache_key_follows_settings_and_source():
    first = cache_key(SETTINGS, ["क"])
    assert first["revision"] == "r" and "indictranstoolkit" in first
    assert cache_key(SETTINGS, ["ख"])["source_sha256"] != first["source_sha256"]
    assert cache_key({**SETTINGS, "num_beams": 1}, ["क"]) != first


# The comparison


def test_compare_reports_differences_bias_and_resolution():
    row = compare([1.0, 2.0, 3.0, 4.0, 5.0], [1.1, 2.2, 2.9, 4.1, 5.0])
    assert row["n"] == 5
    assert row["mean_abs_diff"] == pytest.approx(0.1)
    assert row["median_diff"] == pytest.approx(0.1)
    assert row["median_adjacent_gap"] == pytest.approx(1.0)
    assert row["resolution_ratio"] == pytest.approx(10.0)
    assert row["spearman_rho"] == pytest.approx(1.0) and row["spearman_note"] == ""
    assert 0 <= row["wilcoxon_p_diagnostic"] <= 1


def test_low_resolution_carries_the_rank_note():
    row = compare([1.00, 1.01, 1.02, 1.03], [1.05, 0.97, 1.08, 0.99])
    assert row["resolution_ratio"] < 1 and row["spearman_note"] == RANK_NOTE


def test_identical_values_have_no_bias_test_and_no_note():
    row = compare([1.0, 2.0, 3.0], [1.0, 2.0, 3.0])
    assert row["mean_abs_diff"] == 0 and math.isnan(row["wilcoxon_p_diagnostic"])
    assert math.isnan(row["resolution_ratio"]) and row["spearman_note"] == ""


def test_compare_drops_documents_without_both_values():
    assert compare([1.0, 2.0, math.nan, 4.0], [1.0, 2.5, 3.0, math.nan])["n"] == 2


def test_summary_puts_the_note_beside_spearman_and_never_grades():
    table = pd.DataFrame(
        [
            {
                "measure": "uncertainty_prop",
                **compare([1.0, 1.01, 1.02, 1.03], [1.05, 0.97, 1.08, 0.99]),
            },
            {"measure": "net_stance", **compare([1.0, 2.0, 3.0, 4.0], [1.1, 2.1, 3.1, 4.2])},
        ]
    )
    audit = pd.DataFrame([{"doc_id": "mp_a", **devanagari_audit(UNICODE, 0.8)}])
    text = summary_markdown(table, audit, ["context"])
    row = next(line for line in text.splitlines() if line.startswith("| uncertainty_prop"))
    assert row.endswith(f"| {RANK_NOTE} |")
    other = next(line for line in text.splitlines() if line.startswith("| net_stance"))
    assert RANK_NOTE not in other
    assert "PASS" not in text and "FAIL" not in text


# The script, end to end, on a temporary project with fake models.

NEPALI = {
    "mp_a": ["नेपाल राष्ट्र बैंकले अनिवार्य नगद अनुपात बढाउने निर्णय गर्‍यो।",
             "आगामी वर्ष मुद्रास्फीति बढ्न सक्ने जोखिम रहेको छ।"],
    "mp_b": ["नेपाल राष्ट्र बैंकले अनिवार्य नगद अनुपात घटाउने निर्णय गर्‍यो।",
             "आर्थिक वृद्धि सुस्त रहने अनुमान गरिएको छ।"],
    "mp_c": ["वैधानिक तरलता अनुपात बढाइयो र कसिलो नीति जारी रह्यो।",
             "बाह्य क्षेत्रको जोखिम अनिश्चित रहन सक्छ।"],
}  # fmt: skip
TRANSLATIONS = {
    NEPALI["mp_a"][0]: "The Nepal Rastra Bank decided to raise the CRR this year.",
    NEPALI["mp_a"][1]: "There is a risk that inflation may rise next year.",
    NEPALI["mp_b"][0]: "The Nepal Rastra Bank decided to cut the CRR this year.",
    NEPALI["mp_b"][1]: "Economic growth will remain slow this year, it is estimated.",
    NEPALI["mp_c"][0]: "The SLR was raised and tightening continued during the year.",
    NEPALI["mp_c"][1]: "External sector risk may remain uncertain in the coming year.",
}
ENGLISH = {
    "mp_a": ["The CRR was raised to curb strong demand this year.",
             "Inflation may rise if risks continue next year."],
    "mp_b": ["The CRR was cut to support growth this year.",
             "Growth will stay slow during the year, as expected."],
    "mp_c": ["The SLR was raised and tightening continued this year.",
             "The outlook for exports may stay uncertain and risky."],
}  # fmt: skip


def fake_classify(texts, tokenizer, model, batch_size, max_length):
    out = []
    for text in texts:
        positive = 0.6 if "raise" in text else 0.2
        out.append({"pieces": 9, "truncated": False, "p_positive": positive,
                    "p_negative": 0.2, "p_neutral": 0.8 - positive,
                    "label": "positive" if positive > 0.5 else "neutral"})  # fmt: skip
    return out


def load_script():
    path = Path(__file__).parent.parent / "scripts" / "13_mt_check.py"
    spec = importlib.util.spec_from_file_location("mt_script", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def make_project(root: Path, frozen: bool = True) -> Path:
    for folder in ("config", "interim", "processed", "ne"):
        (root / folder).mkdir()
    rows = []
    for i, doc_id in enumerate(NEPALI):
        (root / "ne" / f"{doc_id}.pdf").write_bytes(b"%PDF-1.4 placeholder")
        row = dict.fromkeys(COLUMNS, "")
        row.update(doc_id=doc_id, fy_bs=f"20{70 + i}/{71 + i}", ne_pdf=f"ne/{doc_id}.pdf")
        rows.append(row)
    write_registry(rows, root / "registry.csv")
    categories = lm_scoring.CATEGORIES
    lines = ["Word," + ",".join(categories)]
    lists = {
        "MAY": ("Uncertainty", "Weak_Modal"),
        "RISK": ("Uncertainty",),
        "RISKS": ("Uncertainty",),
        "UNCERTAIN": ("Uncertainty",),
        "RISKY": ("Uncertainty",),
        "WILL": ("Strong_Modal",),
    }
    for word, member in lists.items():
        lines.append(f"{word}," + ",".join("2009" if c in member else "0" for c in categories))
    (root / "lm.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")
    values = {
        "rules": [{"id": "R4", "window_tokens": 12}],
        "frozen": frozen,
        "terms": TERMS,
    }
    (root / "lexicon.yaml").write_text(yaml.safe_dump(values), encoding="utf-8")
    lexicon = stance.load_lexicon(root / "lexicon.yaml", STANCE_SETTINGS)
    dictionary = lm_scoring.load_dictionary(root / "lm.csv", positive_years_only=True)
    stance_rows, lm_rows, fb_rows = [], [], []
    for doc_id, texts in ENGLISH.items():
        scores = stance.document_scores([(t, True) for t in texts], lexicon)
        stance_rows.append({"doc_id": doc_id, "split": "lexicon_test", **scores})
        lm = lm_scoring.score(texts, dictionary, may_month=lm_scoring.may_month_rule(LM_RULES))
        lm_rows.append({"doc_id": doc_id, **lm})
        fb_rows.append({"doc_id": doc_id, **finbert_module.document_scores(
            texts, fake_classify(texts, None, None, 8, 512))})  # fmt: skip
    # The comparison is of whole documents, so the English scores are the document scope's.
    pd.DataFrame(stance_rows).to_csv(root / "processed" / "stance_scores_document.csv",
                                     index=False)  # fmt: skip
    pd.DataFrame(lm_rows).to_csv(root / "processed" / "lm_scores_document.csv", index=False)
    pd.DataFrame(fb_rows).to_csv(root / "processed" / "finbert_scores_document.csv", index=False)
    config_values = {
        "paths": {"interim": "interim"},
        "scoring_scope": "document",
        "registry": {"path": "registry.csv"},
        "extraction": {"min_upright_share": 0.5},
        "segmentation": {
            "protected_abbreviations": [],
            "min_prose_words": 5,
            "status_phrases": [],
            "header_footer_lines": 0,
            "min_running_pages": 3,
        },  # fmt: skip
        "stance": {
            "lexicon": "lexicon.yaml",
            "scores": "processed/stance_scores.csv",
            **STANCE_SETTINGS,
        },
        "lm": {"path": "processed/lm_scores.csv", "dictionary": "lm.csv", **LM_RULES},
        "finbert": {
            "path": "processed/finbert_scores.csv",
            "model": "fb",
            "revision": "x",
            "batch_size": 8,
            "max_length": 512,
        },  # fmt: skip
        "mt": {
            **SETTINGS,
            "min_devanagari_share": 0.8,
            "max_replacement_share": 0.001,
            "text_name": "{doc_id}.ne.txt",
            "report_name": "{doc_id}.ne.extraction.json",
            "cache_name": "{doc_id}.mt.cache.json",
            "finbert_cache_name": "{doc_id}.mt.finbert.cache.json",
            "mt_text_name": "{doc_id}.mt.en.txt",
            "measures": [
                "hawkish_intensity",
                "dovish_intensity",
                "net_stance",
                "uncertainty_prop",
                "modal_confidence",
                "pos_minus_neg",
                "share_neutral",
            ],  # fmt: skip
            "audit_report": "reports/mt_audit.csv",
            "scores": "processed/mt_scores.csv",
            "report": "reports/mt_check.csv",
            "summary": "reports/mt_check.md",
        },
    }
    config = root / "config" / "config.yaml"
    config.write_text(yaml.safe_dump(config_values, allow_unicode=True), encoding="utf-8")
    return config


def patched(monkeypatch, config: Path, legacy: str | None = None, translator=None):
    script = load_script()

    def extract(path, min_upright_share):
        doc_id = Path(path).stem
        text = LEGACY if doc_id == legacy else "\n".join(NEPALI[doc_id])
        return text + "\n" + PAGE_BREAK, {"pages": 1, "rotated_pages": []}

    def refuse(*args, **kwargs):
        raise AssertionError("translation or a model was reached")

    monkeypatch.setattr(script, "extract_pdf", extract)
    monkeypatch.setattr(script, "load_translator", lambda name, revision: (None, None, None))
    monkeypatch.setattr(script, "translate", translator or refuse)
    monkeypatch.setattr(finbert_module, "load_model", lambda name, revision: (None, None))
    monkeypatch.setattr(finbert_module, "classify", fake_classify)
    monkeypatch.setattr(sys, "argv", ["13_mt_check.py", "--config", str(config)])
    return script


def fake_translate(sentences, tokenizer, model, processor, settings):
    return [{"text": TRANSLATIONS[s]} for s in sentences]


def test_script_stops_on_any_unusable_extraction(tmp_path, monkeypatch, capsys):
    config = make_project(tmp_path)
    script = patched(monkeypatch, config, legacy="mp_b")
    assert script.main() == 1
    err = capsys.readouterr().err
    assert "mp_b: Devanagari share 0.0000 is below 0.8" in err and "mp_a" not in err
    audit = pd.read_csv(tmp_path / "reports" / "mt_audit.csv")
    assert list(audit["doc_id"]) == ["mp_a", "mp_b", "mp_c"]
    assert not (tmp_path / "processed" / "mt_scores_document.csv").exists()


def test_script_translates_nothing_until_the_instruments_are_frozen(tmp_path, monkeypatch, capsys):
    config = make_project(tmp_path, frozen=False)
    script = patched(monkeypatch, config)
    assert script.main() == 1
    assert "instruments are not ready" in capsys.readouterr().err


def test_script_compares_whole_documents_only(tmp_path, monkeypatch, capsys):
    # The translations have no section labels, so the body scope cannot be compared.
    config = make_project(tmp_path)
    values = yaml.safe_load(config.read_text(encoding="utf-8"))
    values["scoring_scope"] = "body"
    config.write_text(yaml.safe_dump(values), encoding="utf-8")
    script = patched(monkeypatch, config)
    assert script.main() == 1
    assert "run with scoring_scope: document" in capsys.readouterr().err


def test_script_compares_every_measure_and_reuses_its_caches(tmp_path, monkeypatch, capsys):
    config = make_project(tmp_path)
    script = patched(monkeypatch, config, translator=fake_translate)
    assert script.main() == 0
    out = capsys.readouterr().out
    assert "PASS" not in out and "FAIL" not in out
    report = pd.read_csv(tmp_path / "reports" / "mt_check_document.csv")
    assert list(report["measure"]) == [
        "hawkish_intensity", "dovish_intensity", "net_stance", "uncertainty_prop",
        "modal_confidence", "pos_minus_neg", "share_neutral",
    ]  # fmt: skip
    assert set(report["n"]) == {3}
    mt_text = (tmp_path / "interim" / "mp_a.mt.en.txt").read_text(encoding="utf-8")
    assert "decided to raise the CRR" in mt_text
    summary = (tmp_path / "reports" / "mt_check_document.md").read_text(encoding="utf-8")
    assert "never an input to main results" in summary
    # A rerun reads the translation and FinBERT caches and calls neither model.
    script = patched(monkeypatch, config)
    monkeypatch.setattr(finbert_module, "classify", lambda *a, **k: pytest.fail("rescored"))
    assert script.main() == 0
