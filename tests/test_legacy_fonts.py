"""Tests for the legacy Nepali font decoder.

Every expectation here is a word that appears in the NRB corpus, taken with its
carrier text straight out of the PDFs, so the tests pin the decoder against the
documents it exists to read rather than against the author's memory of the
Preeti layout. They cover the three transformations that are easy to get
subtly wrong: the i-matra moving right, the reph moving left, and the half form
plus stem glyph composing a full consonant.
"""
import pytest

from nrbnlp.legacy_fonts import (HIMALI, LATIN, PREETI, convert_himali,
                                 convert_preeti, convert_run, font_family)

# (carrier text as stored in the PDF, expected Unicode Devanagari)
PREETI_CASES = [
    ("g]kfn /fi6« a}+s", "नेपाल राष्ट्र बैंक"),
    ("df}lb|s gLlt", "मौद्रिक नीति"),
    ("cfly{s jif{", "आर्थिक वर्ष"),          # reph twice, i-matra, half-sha + stem
    ("@)&(÷*)", "२०७९/८०"),
    ("clwsf/L", "अधिकारी"),                    # i-matra reordering
    ("ueg{/", "गभर्नर"),                        # reph moves left across a cluster
    ("lgdf{0f", "निर्माण"),                     # half-na + stem -> na
    ("j[l4", "वृद्धि"),
    ("k|ltzt", "प्रतिशत"),
    ("Aofhb/", "ब्याजदर"),
    ('d"No', "मूल्य"),
    ("k'¥ofPsf]", "पुर्‍याएको"),                # eyelash ra survives intact
    ("ljB't", "विद्युत"),
    ("pko'{Qm", "उपर्युक्त"),                   # the "m" modifier key
    ("sfo{qmd", "कार्यक्रम"),
    ("d'b|f:kmLlt", "मुद्रास्फीति"),
    ("If]q", "क्षेत्र"),
    ("tYofÍ", "तथ्याङ्क"),
    ("5g\\ .", "छन् ।"),                        # danda, not a full stop
    ("!=%", "१.५"),
    ("k|flKt", "प्राप्ति"),                     # half-pa, not half-pha
    ("ljåt\\", "विद्वत्"),                      # alternate glyphs for shapes
    ("d'›f", "मुद्रा"),                          # that also have a primary key
    ("ug{‘kg]{", "गर्नुपर्ने"),
    ("a}+ls°", "बैंकिङ"),
]


@pytest.mark.parametrize("carrier,expected", PREETI_CASES)
def test_preeti_decoding(carrier, expected):
    assert convert_preeti(carrier) == expected


def test_preeti_reports_unmapped_instead_of_guessing():
    from collections import Counter

    seen = Counter()
    out = convert_preeti("g]kfn†", seen)
    assert seen["†"] == 1
    assert "†" in out  # kept verbatim, never silently dropped


def test_himali_carries_numerals():
    assert convert_himali("13.5") == "१३.५"


def test_font_family_classification():
    assert font_family("EFYFDF+Preeti") == PREETI
    assert font_family("TELRFB+Nagarik-Bold") == PREETI
    assert font_family("XXXXXX+Fontasy Himali") == HIMALI
    assert font_family("FZJGRD+Akshar-Bold") == HIMALI
    assert font_family("DOMUPH+TimesNewRomanPSMT") == LATIN


def test_latin_runs_pass_through_untouched():
    assert convert_run("Website: www.nrb.org.np", LATIN) == "Website: www.nrb.org.np"


def test_decoded_text_is_devanagari():
    from nrbnlp.extraction import devanagari_ratio

    decoded = convert_preeti("cfly{s jif{ @)&( sf] df}lb|s gLlt")
    assert devanagari_ratio(decoded) > 0.5
