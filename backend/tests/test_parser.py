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
    assert any("okunabilir yatay metin bulunamadı" in i.message and i.page == 2 for i in result.issues)


def test_document_without_questions_is_reported():
    result = parse(make_pdf([[(0, "Bu belgede numaralı soru yok, sadece açıklama metni var.")]]))
    assert result.questions == []
    assert any("soru bulunamadı" in i.message for i in result.issues)


def test_non_sequential_numbers_warn():
    lines = question_lines("1.", "Bir?", OPTS) + question_lines("3.", "Üç?", OPTS)
    result = parse(make_pdf([lines]))
    assert any("ardışık değil" in i.message for i in result.issues)


def test_trailing_text_after_options_is_reported():
    lines = question_lines("1.", "Bir?", OPTS) + [(0, "Bu metin hiçbir soruya ait olmayan serbest bir açıklamadır.")]
    result = parse(make_pdf([lines]))
    assert any("bağlanamadı" in i.message for i in result.issues)


def test_shared_passage_becomes_context_not_question():
    lines = question_lines("1.", "Bir?", OPTS) + [
        (0, "2. - 3. soruları aşağıdaki metne göre cevaplayınız."),
        (0, "Ortak okuma parçası burada yer alıyor ve iki soru için kullanılıyor."),
    ]
    lines += question_lines("2.", "Parçaya göre hangisi doğrudur?", OPTS) + question_lines("3.", "Parçaya göre hangisi yanlıştır?", OPTS)
    result = parse(make_pdf([lines]))
    assert [q.number for q in result.questions] == [1, 2, 3]
    assert "Ortak okuma parçası" in result.questions[1].context
    assert "Ortak okuma parçası" in result.questions[2].context
    assert result.questions[0].context == ""
    assert "Ortak okuma" not in result.questions[0].stem


def test_instructions_and_headings_are_not_questions():
    lines = [
        (0, "TÜRKÇE TESTİ"),
        (0, "1. Bu testte 40 soru vardır."),
        (0, "2. Cevaplarınızı, cevap kâğıdının Türkçe Testi için ayrılan kısmına işaretleyiniz."),
    ]
    lines += question_lines("1.", "İlk gerçek soru?", OPTS) + question_lines("2.", "İkinci soru?", OPTS)
    lines += [(0, "SOSYAL BİLİMLER TESTİ"), (0, "1. Bu testte 20 soru vardır.")]
    lines += question_lines("1.", "Sosyal ilk soru?", OPTS)
    result = parse(make_pdf([lines]))
    assert [(q.number, q.stem) for q in result.questions] == [(1, "İlk gerçek soru?"), (2, "İkinci soru?"), (1, "Sosyal ilk soru?")]


def test_options_in_a_grid_with_separate_label_spans():
    lines = [(0, "1. Hangisi doğrudur?"), (20, "A) I        B) II        C) III        D) IV        E) V")]
    lines += question_lines("2.", "Sonraki?", OPTS)
    q = parse(make_pdf([lines])).questions[0]
    assert [(o.label, o.text) for o in q.options] == [("A", "I"), ("B", "II"), ("C", "III"), ("D", "IV"), ("E", "V")]


def test_answer_key_page_is_ignored():
    lines = question_lines("1.", "Soru?", OPTS)
    key = [(0, f"{n}. {'ABCDE'[n % 5]}") for n in range(1, 16)]
    result = parse(make_pdf([lines, key]))
    assert len(result.questions) == 1
    assert any("Cevap anahtarı" in i.message for i in result.issues)


def test_two_column_pages_are_read_column_by_column():
    from tests.pdf_factory import make_two_column_pdf

    def q(n, topic):
        return question_lines(f"{n}.", f"{topic} ile ilgili olarak aşağıdakilerden hangisi doğrudur?", [f"{topic} seçenek {i}" for i in range(1, 6)])

    page1 = (q(1, "Fotosentez") + q(2, "Osmanlı tarihi"), q(3, "Karenin alanı") + q(4, "Ünlü düşmesi"))
    page2 = (q(5, "Atasözleri"), q(6, "Paragraf"))
    pdf = make_two_column_pdf([page1, page2], header="2025-TYT/TÜR", footer="Diğer sayfaya geçiniz.", side_note="Bu soruların telif hakları ÖSYM'ye aittir.")
    result = parse(pdf)
    assert all(p.two_column for p in result.document.pages)
    assert [q.number for q in result.questions] == [1, 2, 3, 4, 5, 6]
    q3 = result.questions[2]
    assert q3.stem.startswith("Karenin alanı") and q3.options[0].text == "Karenin alanı seçenek 1"
    assert q3.options[4].text == "Karenin alanı seçenek 5"
    everything = " ".join(q.stem + " " + " ".join(o.text for o in q.options) for q in result.questions)
    assert "2025-TYT" not in everything and "telif" not in everything and "Diğer sayfaya" not in everything
    assert not [i for i in result.issues if i.severity == "warning"]


def test_booklet_rules_section_is_not_questions():
    rules = [
        (0, "SINAVDA UYULACAK KURALLAR"),
        (0, "1. Sınav salonuna cep telefonu ile girmek yasaktır."),
        (0, "2. Sınav süresi 135 dakikadır."),
        (0, "TÜRKÇE TESTİ"),
    ]
    result = parse(make_pdf([rules + question_lines("1.", "Asıl soru hangisidir?", OPTS)]))
    assert [q.number for q in result.questions] == [1]
    assert result.questions[0].stem.startswith("Asıl soru")
    assert any("açıklamaları soru olarak sayılmadı" in i.message for i in result.issues)
