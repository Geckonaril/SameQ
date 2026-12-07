"""Tekrar soru benzerlik skoru.

Skor bileşenleri (hepsi 0–1):
- Soru kökü: karakter düzeyi (Levenshtein, noktalama dahil) ve kelime düzeyi
  (Levenshtein, noktalama hariç) benzerliğin ortalaması. Karakter düzeyi küçük
  yazım hatalarına toleranslıdır; kelime düzeyi kelime değişikliklerini daha sert
  cezalandırır. İkisinin ortalaması, kalıbı benzer ama içeriği farklı sorulara
  düşük skor verir.
- Şıklar: sıra bağımsız en iyi eşleme. Şık sayısı en fazla 8 olduğundan
  bütün eşlemeler denenir (tam arama); şık sırasının değişmesi skoru düşürmez,
  yalnızca not olarak gösterilir.
- Sayılar: sayılar asla silinmez. Sayı dizileri farklıysa toplam skor
  `NUMERIC_MISMATCH_CAP` ile sınırlandırılır.

Toplam: STEM_WEIGHT * kök + OPTION_WEIGHT * şık. Şık yoksa (veya bir tarafta
ayrıştırılamadıysa) yalnızca kök kullanılır ve bu durum not edilir. Kök
benzerliği `STEM_GATE` altındaysa şıklar skoru yukarı çekemez (A) I … E) V gibi
şablon şıklar farklı soruları eşleştirmesin diye).
"""

from __future__ import annotations

import re
import itertools
from collections import Counter
from dataclasses import dataclass, field

from rapidfuzz.distance import Levenshtein

from app.models import Question
from app.normalization.normalize import extract_numbers, normalize_text, tokens

STEM_WEIGHT = 0.7
OPTION_WEIGHT = 0.3
STEM_GATE = 0.6
NUMERIC_MISMATCH_CAP = 0.65

# Eşikler (ilk hipotez; gerçek veriyle kalibre edilecek)
LEVEL_THRESHOLDS = (
    (0.95, "neredeyse_birebir"),
    (0.85, "guclu"),
    (0.70, "olasi"),
)
REPORT_THRESHOLD = 0.70


@dataclass
class PreparedQuestion:
    question: Question
    stem_norm: str
    stem_tokens: list[str]
    option_norms: list[str]
    option_tokens: list[list[str]]
    numbers: list[str]


@dataclass
class OptionPair:
    label_a: str
    label_b: str
    score: float


@dataclass
class MatchScore:
    total: float
    stem: float
    options: float | None
    option_pairs: list[OptionPair] = field(default_factory=list)
    option_order_changed: bool = False
    numbers_a: list[str] = field(default_factory=list)
    numbers_b: list[str] = field(default_factory=list)
    numeric_mismatch: bool = False
    notes: list[str] = field(default_factory=list)


def prepare(question: Question) -> PreparedQuestion:
    stem_norm = normalize_text(question.stem)
    option_norms = [normalize_text(o.text) for o in question.options]
    all_text = question.stem + " " + " ".join(o.text for o in question.options)
    return PreparedQuestion(
        question=question,
        stem_norm=stem_norm,
        stem_tokens=tokens(stem_norm),
        option_norms=option_norms,
        option_tokens=[tokens(o) for o in option_norms],
        numbers=extract_numbers(all_text),
    )


def text_similarity(a_norm: str, b_norm: str, a_tok: list[str], b_tok: list[str]) -> float:
    if not a_norm and not b_norm:
        return 1.0
    if not a_norm or not b_norm:
        return 0.0
    char = Levenshtein.normalized_similarity(a_norm, b_norm)
    word = Levenshtein.normalized_similarity(a_tok, b_tok) if (a_tok or b_tok) else char
    return (char + word) / 2


def _best_option_alignment(a: PreparedQuestion, b: PreparedQuestion) -> tuple[float, list[OptionPair], bool]:
    n_a, n_b = len(a.option_norms), len(b.option_norms)
    matrix = [
        [text_similarity(a.option_norms[i], b.option_norms[j], a.option_tokens[i], b.option_tokens[j]) for j in range(n_b)]
        for i in range(n_a)
    ]
    small, large = (n_a, n_b) if n_a <= n_b else (n_b, n_a)
    best_sum, best_perm = -1.0, None
    for perm in itertools.permutations(range(large), small):
        if n_a <= n_b:
            s = sum(matrix[i][perm[i]] for i in range(small))
        else:
            s = sum(matrix[perm[i]][i] for i in range(small))
        if s > best_sum:
            best_sum, best_perm = s, perm
    pairs: list[OptionPair] = []
    assert best_perm is not None
    for i in range(small):
        ia, ib = (i, best_perm[i]) if n_a <= n_b else (best_perm[i], i)
        pairs.append(OptionPair(a.question.options[ia].label, b.question.options[ib].label, matrix[ia][ib]))
    # Eksik/fazla şıklar sıfır benzerlik sayılır
    score = best_sum / large
    order_changed = any(p.label_a != p.label_b for p in pairs if p.score >= 0.8)
    return score, pairs, order_changed


def score_pair(a: PreparedQuestion, b: PreparedQuestion) -> MatchScore:
    stem = text_similarity(a.stem_norm, b.stem_norm, a.stem_tokens, b.stem_tokens)
    notes: list[str] = []

    options_score: float | None = None
    pairs: list[OptionPair] = []
    order_changed = False
    a_status, b_status = a.question.options_status, b.question.options_status
    if a_status == "parsed" and b_status == "parsed":
        options_score, pairs, order_changed = _best_option_alignment(a, b)
        if order_changed:
            notes.append("Şıkların sırası farklı.")
    elif a_status == "none" and b_status == "none":
        notes.append("İki soruda da şık bulunamadı; yalnızca soru kökü karşılaştırıldı.")
    else:
        notes.append("Şıklar bir tarafta bulunamadı veya eksik ayrıştırıldı; yalnızca soru kökü karşılaştırıldı.")

    if stem < 0.999:
        notes.insert(0, "Soru kökünde metin farkı var.")
    if options_score is not None and options_score < 0.999:
        notes.append("Bazı şıklarda metin farkı var.")

    if options_score is None or stem < STEM_GATE:
        total = stem
    else:
        total = STEM_WEIGHT * stem + OPTION_WEIGHT * options_score

    numeric_mismatch = _numbers_differ(a, b)
    if numeric_mismatch:
        notes.append("Sayısal değerler farklı.")
        total = min(total, NUMERIC_MISMATCH_CAP)

    return MatchScore(
        total=round(total, 4),
        stem=round(stem, 4),
        options=None if options_score is None else round(options_score, 4),
        option_pairs=pairs,
        option_order_changed=order_changed,
        numbers_a=a.numbers,
        numbers_b=b.numbers,
        numeric_mismatch=numeric_mismatch,
        notes=notes,
    )


# OCR, "I", "II", "III" gibi Roma rakamlarını ve "l" harfini sıkça "1", "11", "111"
# olarak okur. OCR'lı bir soruda yalnızca bu tür belirsiz sayılardaki fark,
# sayısal fark sayılmaz; diğer tüm sayılar yine birebir karşılaştırılır.
_OCR_AMBIGUOUS_NUMBER = re.compile(r"^1{1,3}$")


def _numbers_differ(a: PreparedQuestion, b: PreparedQuestion) -> bool:
    na, nb = Counter(a.numbers), Counter(b.numbers)
    if a.question.ocr or b.question.ocr:
        na = Counter({k: v for k, v in na.items() if not _OCR_AMBIGUOUS_NUMBER.match(k)})
        nb = Counter({k: v for k, v in nb.items() if not _OCR_AMBIGUOUS_NUMBER.match(k)})
    return na != nb


def level_for(score: float) -> str:
    for threshold, name in LEVEL_THRESHOLDS:
        if score >= threshold:
            return name
    return "dusuk"
