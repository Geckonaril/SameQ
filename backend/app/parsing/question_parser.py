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

# Test başındaki yönerge maddeleri ("1. Bu testte 40 soru vardır.")
_INSTRUCTION_RE = re.compile(
    r"^(bu testte|cevaplarınızı|cevap kâğıdı|cevap kağıdı|testte sırasıyla|bu bölümde|sınav süresi)",
    re.IGNORECASE,
)
# Ortak metin başlığı: "37. - 39. soruları aşağıdaki metne göre cevaplayınız."
_CONTEXT_RE = re.compile(
    r"^\s*(?P<a>\d{1,3})\s*\.?\s*(?:[-–—]|ve)\s*(?P<b>\d{1,3})\s*\.?\s*soru",
    re.IGNORECASE,
)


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


_GUIDE_WORDS = ("AÇIKLAMA", "DİKKAT", "DIKKAT", "KURALLAR", "UYARI", "ADAYIN DİKKATİNE")


def _is_guide_heading(text: str) -> bool:
    """Kitapçık açıklama/kural bölümü başlığı (ör. "AÇIKLAMA", "SINAVDA UYULACAK KURALLAR").

    Bu başlıktan sonraki numaralı maddeler, bir test başlığı gelene kadar soru sayılmaz.
    """
    t = text.strip().rstrip("!:.")
    letters = [c for c in t if c.isalpha()]
    if not letters or len(t) > 60 or not all(c.isupper() for c in letters) or "TEST" in t:
        return False
    return any(w in t for w in _GUIDE_WORDS)


def _is_heading(text: str) -> bool:
    """Bölüm başlığı: kısa, tamamı büyük harf satır (ör. "SOSYAL BİLİMLER TESTİ")."""
    t = text.strip()
    letters = [c for c in t if c.isalpha()]
    return 4 <= len(letters) and len(t) <= 60 and all(c.isupper() for c in letters) and "TEST" in t.upper()


def _match_question(line: Line, left_margin: float) -> tuple[int, str] | None:
    margin = line.col_x0 if line.col_x0 else left_margin
    if line.x0 > margin + _X_TOLERANCE:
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


def _add_options(current: _Builder, line: Line) -> bool:
    """Satırdaki şıkları ekler. Sekmeyle ayrılmış hücreler (yan yana dizilmiş
    şıklar) herhangi bir sırada olabilir; tek hücrede ise sıradaki harf beklenir."""
    have = {lbl for lbl, _ in current.options}
    cells = [c for c in line.text.split("\t") if c.strip()]
    if len(cells) > 1:
        parsed = [_match_option(c) for c in cells]
        if all(parsed) and not any(p[0] in have for p in parsed):
            for label, rest in parsed:
                for lbl, txt in _split_inline_options(label, rest):
                    if lbl not in have:
                        current.options.append([lbl, txt])
                        have.add(lbl)
            current.option_x = line.x0 if current.option_x is None else current.option_x
            return True
    opt = _match_option(line.text.replace("\t", " "))
    if opt is None:
        return False
    label, rest = opt
    expected = next((l for l in LETTERS if l not in have), None)
    if label != expected:
        return False
    for lbl, txt in _split_inline_options(label, rest):
        if lbl not in have:
            current.options.append([lbl, txt])
            have.add(lbl)
    current.option_x = line.x0 if current.option_x is None else current.option_x
    return True


def _left_margin(lines: list[Line]) -> float:
    if not lines:
        return 0.0
    xs = sorted(round(l.x0) for l in lines)
    # En soldaki yoğun sütun: alt %10'luk dilim
    return float(xs[max(0, len(xs) // 10 - 1)]) if len(xs) > 10 else float(xs[0])


def _overlaps(y0: float, y1: float, box: tuple[float, float, float, float]) -> bool:
    return box[1] < y1 and box[3] > y0


def _context_for(contexts: list[tuple[int, int, str, int]], builder_index: int, number: int) -> str:
    for a, b, text, start_index in reversed(contexts):
        if start_index <= builder_index and a <= number <= b:
            return text
    return ""


def parse_document(doc: ExtractedDocument) -> ParsedDocument:
    issues: list[ParseIssue] = []
    for info in doc.pages:
        if not info.has_text and info.scanned:
            issues.append(
                ParseIssue(
                    page=info.number,
                    message="Bu sayfa taranmış görünüyor ancak OCR ile de okunamadı; "
                    "sayfa analize dahil edilmedi.",
                )
            )
        elif not info.has_text:
            issues.append(
                ParseIssue(
                    page=info.number,
                    message="Bu sayfada okunabilir yatay metin bulunamadı; sayfa analize dahil edilmedi.",
                    severity="info",
                )
            )
        elif info.ocr:
            issues.append(
                ParseIssue(
                    page=info.number,
                    severity="info",
                    message="Bu sayfa taranmış görünüyor; metin OCR ile okundu. "
                    "Okuma hataları benzerlik skorunu düşürebilir.",
                )
            )

    lines = doc.lines
    margin = _left_margin(lines)
    builders: list[_Builder] = []
    current: _Builder | None = None
    preamble: list[Line] = []
    expected_number: int | None = None
    mode = "question"  # "question" | "instruction" | "context" | "guide"
    context_lines: list[str] = []
    context_range: tuple[int, int] | None = None
    contexts: list[tuple[int, int, str, int]] = []  # (başlangıç, bitiş, metin, builder indeksi)

    def close_context() -> None:
        nonlocal context_lines, context_range
        if context_range is not None:
            text = re.sub(r"^\s*(cevaplayınız|yanıtlayınız)\.?\s*", "", " ".join(context_lines), flags=re.IGNORECASE)
            contexts.append((context_range[0], context_range[1], text, len(builders)))
        context_lines, context_range = [], None

    for line in lines:
        text = line.text.strip()

        if _is_guide_heading(text):
            if current is not None:
                current.closed = True
            close_context()
            mode = "guide"
            issues.append(ParseIssue(page=line.page, message=f"Kitapçık açıklamaları soru olarak sayılmadı: {text}", severity="info"))
            continue

        if _is_heading(text):
            # Yeni test bölümü: numaralandırma yeniden başlayabilir
            if current is not None:
                current.closed = True
            close_context()
            expected_number = None
            mode = "question"
            issues.append(ParseIssue(page=line.page, message=f"Bölüm başlığı: {text}", severity="info"))
            continue

        if mode == "guide":
            continue

        cm = _CONTEXT_RE.match(text)
        if cm:
            close_context()
            if current is not None:
                current.closed = True
            mode = "context"
            context_range = (int(cm.group("a")), int(cm.group("b")))
            context_lines = []
            continue

        q = _match_question(line, margin)
        if q is not None:
            number, rest = q
            if _INSTRUCTION_RE.match(rest):
                if current is not None:
                    current.closed = True
                mode = "instruction"
                issues.append(ParseIssue(page=line.page, message="Test yönergesi soru olarak sayılmadı.", text=text[:200], severity="info"))
                continue
            plausible = (
                expected_number is None
                or number == expected_number
                or number == 1  # yeni test, numaralar baştan başlar
                or (current is not None and (current.options or current.closed) and 0 < number - current.number <= 3)
            )
            if plausible or current is None:
                if mode == "context":
                    close_context()
                mode = "question"
                current = _Builder(number=number, page_start=line.page, page_end=line.page, y_start=line.y0)
                if rest:
                    current.stem_lines.append(rest)
                builders.append(current)
                expected_number = number + 1
                continue

        if mode == "instruction":
            continue
        if mode == "context":
            context_lines.append(text)
            continue
        if current is None:
            preamble.append(line)
            continue

        if not current.closed and _add_options(current, line):
            current.page_end = line.page
            continue

        if current.options and not current.closed:
            # Şık devam satırı mı, yoksa şıklardan sonra gelen bağımsız metin mi?
            if current.option_x is not None and line.x0 >= current.option_x - _X_TOLERANCE:
                current.options[-1][1] += " " + text
                current.page_end = line.page
                continue
            current.closed = True
        if current.closed:
            current.trailing.append((line.page, text))
            continue
        current.stem_lines.append(text)
        current.page_end = line.page
    close_context()

    if preamble:
        text = " ".join(l.text.strip() for l in preamble)
        # Belge başlığı gibi kısa ön metinler yaygındır; yine de bildirilir.
        issues.append(
            ParseIssue(
                page=preamble[0].page,
                message="İlk sorudan önceki metin bir soruya bağlanmadı (başlık veya yönerge olabilir).",
                text=text[:300],
                severity="info",
            )
        )

    questions: list[Question] = []
    seen_numbers: dict[int, int] = {}
    for b in builders:
        warnings: list[str] = []
        stem = " ".join(s.replace("\t", " ") for s in b.stem_lines if s)
        if not stem:
            warnings.append("Soru kökü metni bulunamadı.")
        options = sorted((Option(label=l, text=t.replace("\t", " ").strip()) for l, t in b.options), key=lambda o: o.label)
        if options and [o.label for o in options] != list(LETTERS[: len(options)]):
            warnings.append("Şık harfleri eksik veya sırası bozuk.")
        if not options:
            status = "none"
        elif all(not o.text for o in options):
            status = "partial"
            warnings.append("Şıklar metin olarak okunamadı (formül veya görsel olabilir); yalnızca soru kökü karşılaştırılır.")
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
        span_pages = [info for info in doc.pages if b.page_start <= info.number <= b.page_end]
        if any(info.ocr for info in span_pages):
            warnings.append("Soru taranmış sayfadan OCR ile okundu; okuma hataları olabilir.")
        elif any(info.image_boxes for info in span_pages):
            warnings.append("Soruyla aynı sayfada görsel var; görseller karşılaştırılmaz.")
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
                context=_context_for(contexts, builders.index(b), b.number),
                ocr=any(info.ocr for info in span_pages),
            )
        )

    # Cevap anahtarı sayfaları: sayfada çok sayıda "soru" var ve kökleri tek harf
    short_by_page: dict[int, int] = {}
    for q in questions:
        if not q.options and len(q.stem.split()[0] if q.stem.split() else "") <= 1:
            short_by_page[q.page_start] = short_by_page.get(q.page_start, 0) + 1
    key_pages = {pg for pg, n in short_by_page.items() if n >= 10}
    if key_pages:
        questions = [q for q in questions if q.page_start not in key_pages]
        issues = [i for i in issues if i.page not in key_pages]
        for pg in sorted(key_pages):
            issues.append(ParseIssue(page=pg, message="Cevap anahtarı sayfası analize dahil edilmedi.", severity="info"))

    if not questions and any(p.has_text for p in doc.pages):
        issues.append(ParseIssue(page=1, message="Belgede numaralı soru bulunamadı."))
    else:
        # Her test bölümünde numaralar 1'den başlayıp ardışık gitmeli
        sections: list[list[int]] = []
        for q in questions:
            if not sections or (q.number == 1 and sections[-1]):
                sections.append([])
            sections[-1].append(q.number)
        if any(sec != list(range(sec[0], sec[0] + len(sec))) for sec in sections if sec):
            issues.append(
                ParseIssue(page=1, message="Soru numaraları ardışık değil; bazı sorular ayrıştırılamamış olabilir.")
            )

    return ParsedDocument(document=doc, questions=questions, issues=issues)
