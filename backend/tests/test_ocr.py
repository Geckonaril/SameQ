"""Taranmış (yalnızca görsel içeren) sayfalar için OCR testleri."""

from __future__ import annotations

import pytest

from app.extraction import ocr
from app.extraction.extractor import extract_document
from app.models import Option, Question
from app.parsing.question_parser import parse_document
from app.reporting.analysis import InputFile, run_analysis
from app.similarity.scorer import prepare, score_pair
from tests.pdf_factory import make_pdf, make_scanned_pdf, question_lines

needs_tessdata = pytest.mark.skipif(
    not ocr.ocr_available(),
    reason="OCR dil verisi yok (python packaging/tessdata_indir.py ile indirin)",
)

QUESTIONS = [
    question_lines(
        "1.",
        "Aşağıdaki cümlelerin hangisinde yazım yanlışı yapılmıştır?",
        ["Bugün hava çok güzel.", "Yarın okula gideceğiz.", "Kitabı masaya bıraktı.", "Akşam yemeği hazır.", "Herkes bahçede oturuyor."],
    ),
    question_lines(
        "2.",
        "Bir manav 240 kilogram elmanın üçte birini sattı. Geriye kaç kilogram elma kalmıştır?",
        ["60", "80", "120", "160", "180"],
    ),
]


def _text_pdf() -> bytes:
    return make_pdf([QUESTIONS[0] + QUESTIONS[1]])


def test_scanned_page_is_detected():
    import pymupdf

    with pymupdf.open(stream=make_scanned_pdf(_text_pdf()), filetype="pdf") as doc:
        assert ocr.needs_ocr(doc[0])
    with pymupdf.open(stream=_text_pdf(), filetype="pdf") as doc:
        assert not ocr.needs_ocr(doc[0])


def test_without_ocr_scanned_page_is_reported_and_skipped():
    doc = extract_document("f", "tarama.pdf", make_scanned_pdf(_text_pdf()), use_ocr=False)
    assert doc.pages[0].has_text is False and doc.pages[0].ocr is False
    parsed = parse_document(doc)
    assert parsed.questions == []
    assert any("OCR ile de okunamadı" in i.message for i in parsed.issues)


@needs_tessdata
def test_scanned_page_is_read_with_ocr():
    pages: list[tuple[int, int, bool]] = []
    doc = extract_document("f", "tarama.pdf", make_scanned_pdf(_text_pdf()), on_page=lambda p, t, o: pages.append((p, t, o)))
    assert pages == [(1, 1, True)]
    assert doc.pages[0].ocr and doc.pages[0].has_text
    parsed = parse_document(doc)
    assert [q.number for q in parsed.questions] == [1, 2]
    q2 = parsed.questions[1]
    assert q2.ocr
    assert "240" in q2.stem
    assert [o.label for o in q2.options] == ["A", "B", "C", "D", "E"]
    assert any("OCR" in w for w in q2.warnings)
    assert any(i.severity == "info" and "OCR" in i.message for i in parsed.issues)


@needs_tessdata
def test_scanned_copy_matches_original():
    text = _text_pdf()
    result = run_analysis([InputFile("a", "asil.pdf", text), InputFile("b", "tarama.pdf", make_scanned_pdf(text))])
    pairs = {(m.question_a.number, m.question_b.number): m for m in result.matches}
    assert set(pairs) == {(1, 1), (2, 2)}
    assert all(m.score.total >= 0.85 for m in pairs.values())


def _q(stem: str, is_ocr: bool) -> Question:
    opts = [Option(label=chr(65 + i), text=t) for i, t in enumerate(["I ve II", "I ve III", "II ve III", "Yalnız I", "Yalnız II"])]
    return Question(file_id="x", number=1, page_start=1, page_end=1, stem=stem, options=opts, options_status="parsed", ocr=is_ocr)


def test_ocr_roman_numeral_misreads_are_not_numeric_differences():
    original = _q("Numaralanmış cümlelerden hangileri (I) ve (II) birbiriyle çelişir?", False)
    scanned = _q("Numaralanmış cümlelerden hangileri (1) ve (11) birbiriyle çelişir?", True)
    assert not score_pair(prepare(original), prepare(scanned)).numeric_mismatch
    # OCR olmayan iki soru arasında aynı fark sayısal farktır.
    typed = _q("Numaralanmış cümlelerden hangileri (1) ve (11) birbiriyle çelişir?", False)
    assert score_pair(prepare(original), prepare(typed)).numeric_mismatch


def test_ocr_does_not_hide_real_number_differences():
    a = _q("Bir manav 240 kilogram elma sattı.", False)
    b = _q("Bir manav 250 kilogram elma sattı.", True)
    ms = score_pair(prepare(a), prepare(b))
    assert ms.numeric_mismatch and ms.total <= 0.65
