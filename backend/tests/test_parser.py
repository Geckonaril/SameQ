import pytest

from app.extraction.extractor import extract_document
from app.parsing.question_parser import parse_document
from tests.pdf_factory import make_pdf, question_lines

OPTS = ["birinci seçenek", "ikinci seçenek", "üçüncü seçenek", "dördüncü seçenek", "beşinci seçenek"]


def parse(pdf: bytes):
    return parse_document(extract_document("f1", "test.pdf", pdf))


@pytest.mark.parametrize("fmt", ["{n}.", "{n})", "Soru {n}", "{n}-"])
def test_question_number_formats(fmt):
    lines = []
    for n in (1, 2, 3):
        lines += question_lines(fmt.format(n=n), f"Soru kökü numara {n} için metin?", OPTS)
    result = parse(make_pdf([lines]))
    assert [q.number for q in result.questions] == [1, 2, 3]
    assert all(q.options_status == "parsed" and len(q.options) == 5 for q in result.questions)


@pytest.mark.parametrize("opt_fmt", ["{L}) {T}", "{L}. {T}", "({L}) {T}", "{l}) {T}"])
def test_option_formats(opt_fmt):
    lines = question_lines("1.", "Hangisi doğrudur?", OPTS, opt_fmt) + question_lines("2.", "Hangisi yanlıştır?", OPTS, opt_fmt)
    result = parse(make_pdf([lines]))
    assert len(result.questions) == 2
    q = result.questions[0]
    assert [o.label for o in q.options] == ["A", "B", "C", "D", "E"]
    assert q.options[1].text == "ikinci seçenek"


def test_inline_options_on_one_line():
    lines = [(0, "1. Hangisi asal sayıdır?"), (20, "A) 4 B) 6 C) 7 D) 9 E) 15")]
    q = parse(make_pdf([lines])).questions[0]
    assert [(o.label, o.text) for o in q.options] == [("A", "4"), ("B", "6"), ("C", "7"), ("D", "9"), ("E", "15")]


def test_question_split_across_pages():
    page1 = question_lines("1.", "İlk soru metni?", OPTS) + [(0, "2. Sayfa sonunda başlayan soru"), (20, "A) bir"), (20, "B) iki")]
    page2 = [(20, "C) üç"), (20, "D) dört"), (20, "E) beş")] + question_lines("3.", "Üçüncü soru?", OPTS)
    result = parse(make_pdf([page1, page2]))
    q2 = result.questions[1]
    assert q2.number == 2 and q2.page_start == 1 and q2.page_end == 2
    assert [o.text for o in q2.options] == ["bir", "iki", "üç", "dört", "beş"]


def test_multiline_stem_and_roman_items_stay_in_stem():
    lines = [
        (0, "1."),
        (20, "I. Birinci yargı cümlesi."),
        (20, "II. İkinci yargı cümlesi."),
        (0, "Yukarıdaki yargılardan hangileri doğrudur?"),
    ] + [(20, f"{chr(65 + i)}) {t}") for i, t in enumerate(["I", "II", "I ve II", "Hiçbiri", "Hepsi"])]
    q = parse(make_pdf([lines])).questions[0]
    assert "I. Birinci yargı" in q.stem and "hangileri doğrudur" in q.stem
    assert len(q.options) == 5


def test_open_ended_question_has_no_options():
    lines = [(0, "1. Bir üçgenin iç açıları toplamı kaç derecedir? Açıklayınız.")]
    q = parse(make_pdf([lines])).questions[0]
    assert q.options_status == "none" and q.options == []


def test_empty_page_is_reported():
    result = parse(make_pdf([question_lines("1.", "Soru?", OPTS), []]))
    assert any("seçilebilir metin bulunamadı" in i.message and i.page == 2 for i in result.issues)


def test_document_without_questions_is_reported():
    result = parse(make_pdf([[(0, "Bu belgede numaralı soru yok, sadece açıklama metni var.")]]))
    assert result.questions == []
    assert any("soru bulunamadı" in i.message for i in result.issues)


def test_non_sequential_numbers_warn():
    lines = question_lines("1.", "Bir?", OPTS) + question_lines("3.", "Üç?", OPTS)
    result = parse(make_pdf([lines]))
    assert any("ardışık değil" in i.message for i in result.issues)


def test_trailing_text_after_options_is_reported():
    lines = question_lines("1.", "Bir?", OPTS) + [(0, "6-10. soruları aşağıdaki metne göre cevaplayınız.")]
    result = parse(make_pdf([lines]))
    assert any("bağlanamadı" in i.message for i in result.issues)
