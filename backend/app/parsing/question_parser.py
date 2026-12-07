"""Satırlardan soru, soru kökü ve şıkları ayrıştırır.

Kurallar (ilk sürüm):
- Soru başlangıcı: sol kenara yakın bir satırın `1.`, `1)`, `1-`, `Soru 1` vb. ile
  başlaması. Numaralar mümkünse ardışık olmalı; değilse uyarı üretilir.
- Şık: `A)`, `A.`, `(A)`, `a)` biçimleri. Şıklar A'dan başlayarak sırayla
  gelmelidir; aynı satırda birden çok şık olabilir.
- Soru kökü: numaradan ilk şıkka kadar olan bütün metin (paragraf, öncüller,
  soru cümlesi dahil).
- Hiçbir metin sessizce atılmaz: ilk sorudan önceki ya da şıklardan sonra kalan
  ve bir soruya bağlanamayan metin `ParseIssue` olarak raporlanır.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from app.models import ExtractedDocument, Line, Option, ParsedDocument, ParseIssue, Question

LETTERS = "ABCDEFGH"

_QUESTION_RE = re.compile(
    r"^\s*(?:soru\s*(?P<n1>\d{1,3})\s*[.):\-]?|(?P<n2>\d{1,3})\s*(?:[.)]|-(?!\d)))\s*(?P<rest>.*)$",
    re.IGNORECASE,
)
_OPTION_RE = re.compile(r"^\s*(?:\((?P<l1>[A-Ha-h])\)|(?P<l2>[A-Ha-h])\s*[).])\s*(?P<rest>.*)$")
# Aynı satırdaki sonraki şık etiketleri: boşluktan sonra "B)" ya da "(B)"
_INLINE_OPTION_RE = re.compile(r"\s(?:\((?P<l1>[A-Ha-h])\)|(?P<l2>[A-Ha-h])\))\s")

_X_TOLERANCE = 6.0


@dataclass
class _Builder:
    number: int
    page_start: int
    page_end: int
    stem_lines: list[str] = field(default_factory=list)
    options: list[list[str]] = field(default_factory=list)  # [label, text]
    option_x: float | None = None
    closed: bool = False  # şıklardan sonra bağımsız metin geldi
    trailing: list[tuple[int, str]] = field(default_factory=list)
    has_image: bool = False
    y_start: float = 0.0


def _match_question(line: Line, left_margin: float) -> tuple[int, str] | None:
    if line.x0 > left_margin + _X_TOLERANCE:
        return None
    m = _QUESTION_RE.match(line.text)
    if not m:
        return None
    number = int(m.group("n1") or m.group("n2"))
    if number == 0:
        return None
    return number, m.group("rest").strip()


def _match_option(text: str) -> tuple[str, str] | None:
    m = _OPTION_RE.match(text)
    if not m:
        return None
    label = (m.group("l1") or m.group("l2")).upper()
    rest = m.group("rest")
    # "a) " küçük harf ise yalnızca gerçek etiket gibi görünüyorsa kabul et
    return label, rest


def _split_inline_options(first_label: str, text: str) -> list[tuple[str, str]]:
    """'A) x B) y C) z' gibi tek satırda birden fazla şıkkı böler."""
    parts: list[tuple[str, str]] = []
    current_label = first_label
    remaining = text
    while True:
        expected = LETTERS[LETTERS.index(current_label) + 1] if current_label != LETTERS[-1] else None
        if expected is None:
            break
        found = None
        for m in _INLINE_OPTION_RE.finditer(" " + remaining + " "):
            label = (m.group("l1") or m.group("l2")).upper()
            if label == expected:
                found = m
                break
        if not found:
            break
        start = found.start() - 1 if found.start() > 0 else 0
        parts.append((current_label, remaining[:start].strip()))
        remaining = remaining[found.end() - 1 :].strip()
        current_label = expected
    parts.append((current_label, remaining.strip()))
    return parts


def _left_margin(lines: list[Line]) -> float:
    if not lines:
        return 0.0
    xs = sorted(round(l.x0) for l in lines)
    # En soldaki yoğun sütun: alt %10'luk dilim
    return float(xs[max(0, len(xs) // 10 - 1)]) if len(xs) > 10 else float(xs[0])


def _overlaps(y0: float, y1: float, box: tuple[float, float, float, float]) -> bool:
    return box[1] < y1 and box[3] > y0


def parse_document(doc: ExtractedDocument) -> ParsedDocument:
    issues: list[ParseIssue] = []
    for info in doc.pages:
        if not info.has_text:
            issues.append(
                ParseIssue(
                    page=info.number,
                    message="Bu sayfada seçilebilir metin bulunamadı (taranmış olabilir). "
                    "OCR ilk sürümde desteklenmediği için sayfa analize dahil edilmedi.",
                )
            )

    lines = doc.lines
    margin = _left_margin(lines)
    builders: list[_Builder] = []
    current: _Builder | None = None
    preamble: list[Line] = []
    expected_number: int | None = None

    for line in lines:
        q = _match_question(line, margin)
        if q is not None:
            number, rest = q
            plausible = expected_number is None or number == expected_number or (
                current is not None and (current.options or current.closed) and number > (current.number)
            )
            if plausible or current is None:
                current = _Builder(number=number, page_start=line.page, page_end=line.page, y_start=line.y0)
                if rest:
                    current.stem_lines.append(rest)
                builders.append(current)
                expected_number = number + 1
                continue
        if current is None:
            preamble.append(line)
            continue

        current.page_end = line.page
        opt = _match_option(line.text)
        if opt is not None:
            label, rest = opt
            expected_label = LETTERS[len(current.options)] if len(current.options) < len(LETTERS) else None
            if label == expected_label and not current.closed:
                for lbl, txt in _split_inline_options(label, rest):
                    current.options.append([lbl, txt])
                current.option_x = line.x0 if current.option_x is None else current.option_x
                continue

        if current.options and not current.closed:
            # Şık devam satırı mı, yoksa şıklardan sonra gelen bağımsız metin mi?
            if current.option_x is not None and line.x0 >= current.option_x - _X_TOLERANCE:
                current.options[-1][1] += " " + line.text.strip()
                continue
            current.closed = True
        if current.closed:
            current.trailing.append((line.page, line.text.strip()))
            continue
        current.stem_lines.append(line.text.strip())

    if preamble:
        text = " ".join(l.text.strip() for l in preamble)
        # Belge başlığı gibi kısa ön metinler yaygındır; yine de bildirilir.
        issues.append(
            ParseIssue(
                page=preamble[0].page,
                message="İlk sorudan önceki metin bir soruya bağlanmadı (başlık veya yönerge olabilir).",
                text=text[:300],
                severity="info" if len(text) <= 120 else "warning",
            )
        )

    questions: list[Question] = []
    seen_numbers: dict[int, int] = {}
    for b in builders:
        warnings: list[str] = []
        stem = " ".join(s for s in b.stem_lines if s)
        if not stem:
            warnings.append("Soru kökü metni bulunamadı.")
        options = [Option(label=l, text=t.strip()) for l, t in b.options]
        if not options:
            status = "none"
        elif len(options) < 2 or any(not o.text for o in options):
            status = "partial"
            warnings.append("Şıklar eksik veya boş ayrıştırıldı.")
        else:
            status = "parsed"
        if b.trailing:
            txt = " ".join(t for _, t in b.trailing)
            issues.append(
                ParseIssue(
                    page=b.trailing[0][0],
                    message=f"{b.number}. sorunun şıklarından sonra gelen metin bir soruya bağlanamadı.",
                    text=txt[:300],
                )
            )
            warnings.append("Şıklardan sonra soruya bağlanamayan metin var.")
        for info in doc.pages:
            if b.page_start <= info.number <= b.page_end and info.image_boxes:
                warnings.append("Soruyla aynı sayfada görsel var; görseller karşılaştırılmaz.")
                break
        if b.number in seen_numbers:
            warnings.append(f"Soru numarası {b.number} belgede birden fazla kez geçiyor.")
        seen_numbers[b.number] = seen_numbers.get(b.number, 0) + 1
        questions.append(
            Question(
                file_id=doc.file_id,
                number=b.number,
                page_start=b.page_start,
                page_end=b.page_end,
                stem=stem,
                options=options,
                options_status=status,
                warnings=warnings,
            )
        )

    if not questions and any(p.has_text for p in doc.pages):
        issues.append(ParseIssue(page=1, message="Belgede numaralı soru bulunamadı."))
    else:
        numbers = [q.number for q in questions]
        if numbers and numbers != list(range(numbers[0], numbers[0] + len(numbers))):
            issues.append(
                ParseIssue(page=1, message="Soru numaraları ardışık değil; bazı sorular ayrıştırılamamış olabilir.")
            )

    return ParsedDocument(document=doc, questions=questions, issues=issues)
