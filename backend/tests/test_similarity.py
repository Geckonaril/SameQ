import pytest

from app.models import Option, Question
from app.similarity.diff import word_diff
from app.similarity.scorer import REPORT_THRESHOLD, level_for, prepare, score_pair
from evaluation.evaluate import metrics, score, to_question
from evaluation.labeled_pairs import BASE, Q, build_pairs

PAIRS = build_pairs()


def _s(a: Q, b: Q):
    return score_pair(prepare(to_question(a, "a")), prepare(to_question(b, "b")))


@pytest.mark.parametrize("pair", [p for p in PAIRS if p.label == "repeat"], ids=lambda p: p.category)
def test_repeats_score_high(pair):
    assert score(pair) >= 0.95


@pytest.mark.parametrize("pair", [p for p in PAIRS if p.label == "different"], ids=lambda p: p.category)
def test_different_questions_are_not_reported(pair):
    assert score(pair) < REPORT_THRESHOLD


def test_numeric_difference_is_capped():
    m = _s(Q("25 + 30 = ?"), Q("25 + 35 = ?"))
    assert m.numeric_mismatch and m.total <= 0.65
    assert "Sayısal değerler farklı." in m.notes


def test_option_order_does_not_matter_but_is_noted():
    q = BASE[2]
    m = _s(q, Q(q.stem, tuple(reversed(q.options))))
    assert m.total == 1.0 and m.option_order_changed
    assert "Şıkların sırası farklı." in m.notes


def test_same_stem_different_options_shows_components_separately():
    q = BASE[1]
    m = _s(q, Q(q.stem, ("Birinci", "İkinci", "Üçüncü", "Dördüncü", "Beşinci")))
    assert m.stem == 1.0 and m.options is not None and m.options < 0.5
    assert m.total < 0.85


def test_several_changed_words_fall_to_review_band():
    pair = next(p for p in PAIRS if p.category == "11_birkac_kelime_degisimi")
    assert 0.70 <= score(pair) < 0.85


def test_missing_options_on_one_side_uses_stem_only():
    a = Question("a", 1, 1, 1, "Hangisi doğrudur?", [Option("A", "x"), Option("B", "y")], "parsed")
    b = Question("b", 1, 1, 1, "Hangisi doğrudur?", [], "none")
    m = score_pair(prepare(a), prepare(b))
    assert m.options is None and m.total == 1.0
    assert any("yalnızca soru kökü" in n for n in m.notes)


def test_template_options_cannot_lift_unrelated_stems():
    a = Q("Bu parçadaki altı çizili sözcüklerin hangisinde ünlü düşmesi vardır?", ("I", "II", "III", "IV", "V"))
    b = Q("Yüksel Pazarkaya, Rilke'nin tüm şiirlerini dilimize kazandırdı. Hangisi yanlıştır?", ("I", "II", "III", "IV", "V"))
    assert _s(a, b).total < 0.6


def test_metrics_on_labeled_set():
    results = [(p, score(p)) for p in PAIRS]
    m = metrics(results, REPORT_THRESHOLD)
    assert m["precision"] >= 0.95 and m["recall"] >= 0.95


def test_levels():
    assert level_for(0.97) == "neredeyse_birebir"
    assert level_for(0.9) == "guclu"
    assert level_for(0.75) == "olasi"
    assert level_for(0.5) == "dusuk"


def test_word_diff_ignores_whitespace_and_marks_changes():
    a, b = word_diff("hangisinde ünlü  düşmesi yoktur?", "hangisinde ünlü\ndüşmesi var değildir?")
    assert [s["text"] for s in a if s["changed"]] == ["yoktur?"]
    assert [s["text"] for s in b if s["changed"]] == ["var değildir?"]
