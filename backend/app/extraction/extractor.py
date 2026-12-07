"""PyMuPDF ile metin çıkarımı ve okuma sırası.

PDF içerik akışındaki metin sırası görsel okuma sırasıyla aynı değildir; bu yüzden
satırlar sayfadaki konumlarına göre yeniden sıralanır.

Adımlar:
1. Yatay olmayan (dikey/döndürülmüş) metin atılır; sınav kitapçıklarında bunlar
   genellikle kenardaki telif ve kitapçık bilgileridir.
2. Sayfa iki sütunluysa sütun arası boşluk (gutter) bulunur. Tam genişlikteki
   satırlar (test başlıkları, ortak yönergeler) sayfayı yatay bantlara böler;
   her bantta önce sol, sonra sağ sütun okunur.
3. Aynı sütunda aynı satır hizasındaki parçalar birleştirilir. Aralarında geniş
   boşluk varsa (yan yana dizilmiş şıklar gibi) sekme karakteriyle ayrılır.
4. Birden çok sayfada tekrar eden üst/alt bilgiler, telif notları ve sayfa
   numaraları atılır.
"""

from __future__ import annotations

import re
from collections import Counter, defaultdict
from collections.abc import Callable

import pymupdf

from app.extraction import ocr
from app.models import ExtractedDocument, Line, PageInfo

_PAGE_NUMBER_RE = re.compile(r"^\s*(sayfa\s*)?\d{1,3}(\s*/\s*\d{1,3})?\s*$", re.IGNORECASE)
_FOOTER_PHRASES = re.compile(
    r"diğer sayfaya geçiniz|telif hakları|yazılı izni olmaksızın|testi bitti|cevaplarınızı kontrol ediniz",
    re.IGNORECASE,
)
_OPTION_OR_QUESTION_RE = re.compile(r"^\s*(\(?[A-Ea-e][).]|\d{1,3}\s*[.)])")
_MARGIN_RATIO = 0.10
_GAP_FACTOR = 1.5  # bu kadar yazı boyu kadar boşluk "ayrı hücre" sayılır


def _raw_lines(page: pymupdf.Page, textpage: pymupdf.TextPage | None = None) -> tuple[list[tuple[Line, list[Line]]], int]:
    """Yatay satırları ve her satırın span parçalarını döndürür.

    `textpage` verilirse (OCR sonucu) metin onun üzerinden okunur.
    """
    if textpage is not None:
        raw = page.get_text("dict", textpage=textpage)
    else:
        raw = page.get_text("dict", flags=pymupdf.TEXTFLAGS_TEXT & ~pymupdf.TEXT_PRESERVE_IMAGES)
    out: list[tuple[Line, list[Line]]] = []
    rotated = 0
    pno = page.number + 1
    for block in raw["blocks"]:
        if block.get("type") != 0:
            continue
        for ln in block["lines"]:
            dx, dy = ln.get("dir", (1, 0))
            spans = [s for s in ln["spans"] if s["text"].strip()]
            if not spans:
                continue
            if abs(dy) > 0.2 or dx < 0:
                rotated += 1
                continue
            pieces = [
                Line(page=pno, x0=s["bbox"][0], y0=s["bbox"][1], x1=s["bbox"][2], y1=s["bbox"][3], text=s["text"], size=s["size"])
                for s in spans
            ]
            whole = _join_row(pieces)
            out.append((whole, pieces))
    return out, rotated


def _join_row(pieces: list[Line]) -> Line:
    """Aynı satırdaki parçaları soldan sağa birleştirir; geniş boşlukta sekme bırakır."""
    pieces = sorted(pieces, key=lambda p: p.x0)
    text = ""
    prev = None
    for p in pieces:
        if prev is not None:
            gap = p.x0 - prev.x1
            size = max(prev.size, p.size, 1.0)
            if gap > size * _GAP_FACTOR:
                sep = "\t"
            elif gap < size * 0.12 or text.endswith(" ") or p.text.startswith(" "):
                sep = ""
            else:
                sep = " "
            text = text.rstrip(" ") + sep if sep == "\t" else text + sep
            text += p.text.lstrip(" ") if sep == "\t" else p.text
        else:
            text = p.text
        prev = p
    first = pieces[0]
    return Line(
        page=first.page,
        x0=min(p.x0 for p in pieces),
        y0=min(p.y0 for p in pieces),
        x1=max(p.x1 for p in pieces),
        y1=max(p.y1 for p in pieces),
        text=text,
        column=first.column,
        col_x0=first.col_x0,
        size=max(p.size for p in pieces),
    )


def _find_gutter(lines: list[Line], width: float) -> float | None:
    """İki sütunlu düzende sütun arası boşluğun x konumu; tek sütunsa None."""
    body = [l for l in lines if (l.x1 - l.x0) > 2]
    if len(body) < 6:
        return None
    best_x, best_cross = None, None
    candidates = []
    x = width * 0.30
    while x <= width * 0.70:
        cross = sum(1 for l in body if l.x0 < x - 1 and l.x1 > x + 1)
        candidates.append((cross, abs(x - width / 2), x))
        x += 2
    min_cross = min(c[0] for c in candidates)
    # En az kesişimli x'ler arasından en geniş kesintisiz bandı seç (gerçek sütun arası)
    # Başlık gibi birkaç tam genişlik parça her x'i kesebilir; bu yüzden küçük bir pay bırakılır
    tolerance = max(2, int(len(body) * 0.03))
    xs = sorted(c[2] for c in candidates if c[0] <= min_cross + tolerance)
    runs: list[list[float]] = [[xs[0]]]
    for v in xs[1:]:
        if v - runs[-1][-1] <= 2.01:
            runs[-1].append(v)
        else:
            runs.append([v])
    widest = max(runs, key=lambda r: (r[-1] - r[0], -abs((r[0] + r[-1]) / 2 - width / 2)))
    best_x = (widest[0] + widest[-1]) / 2
    best_cross = sum(1 for l in body if l.x0 < best_x - 1 and l.x1 > best_x + 1)
    left = sum(1 for l in body if l.x1 <= best_x + 1)
    right = sum(1 for l in body if l.x0 >= best_x - 1)
    total = left + right + best_cross
    if left >= 3 and right >= 3 and right >= total * 0.15 and left >= total * 0.15 and best_cross <= total * 0.25:
        return best_x
    return None


def _merge_row(pieces: list[Line]) -> list[Line]:
    """Parçaları satırlara kümeler (dikey orta noktası yakın olanlar) ve birleştirir."""
    pieces = sorted(pieces, key=lambda l: (l.y0 + l.y1) / 2)
    rows: list[list[Line]] = []
    for p in pieces:
        mid = (p.y0 + p.y1) / 2
        if rows:
            ref = rows[-1][0]
            ref_mid = (ref.y0 + ref.y1) / 2
            height = max(min(ref.y1 - ref.y0, p.y1 - p.y0), 1.0)
            if abs(mid - ref_mid) < height * 0.45:
                rows[-1].append(p)
                continue
        rows.append([p])
    merged = [_join_row(r) for r in rows]
    merged.sort(key=lambda l: (l.y0, l.x0))
    return merged


def _left_edge(lines: list[Line]) -> float:
    xs = sorted(l.x0 for l in lines)
    if not xs:
        return 0.0
    return xs[min(len(xs) - 1, len(xs) // 10)] if len(xs) > 10 else xs[0]


def _order_page(raw: list[tuple[Line, list[Line]]], width: float) -> tuple[list[Line], bool]:
    # Sütun arası, span parçaları üzerinden aranır: PDF bazen iki sütundaki metni
    # tek "satır" olarak yazar, ama parçalar sütunlara göre ayrıdır.
    gutter = _find_gutter([p for _, ps in raw for p in ps], width)
    if gutter is None:
        merged = _merge_row([p for _, ps in raw for p in ps])
        edge = _left_edge(merged)
        for l in merged:
            l.column, l.col_x0 = 0, edge
        return merged, False

    pieces_all = [p for _, ps in raw for p in ps]
    left_all = [l for l in pieces_all if l.x1 <= gutter + 1]
    right_all = [l for l in pieces_all if l.x0 >= gutter - 1]
    left_edge, right_edge = _left_edge(left_all), _left_edge(right_all)

    # Bantlara böl: tam genişlik satırları ayırıcıdır
    ordered: list[Line] = []
    band_left: list[Line] = []
    band_right: list[Line] = []

    def flush() -> None:
        for group, col, edge in ((band_left, 1, left_edge), (band_right, 2, right_edge)):
            for l in _merge_row(group):
                l.column, l.col_x0 = col, edge
                ordered.append(l)
        band_left.clear()
        band_right.clear()

    for l, ps in sorted(raw, key=lambda t: (t[0].y0, t[0].x0)):
        if not any(p.x0 < gutter - 1 and p.x1 > gutter + 1 for p in ps):
            band_left.extend(p for p in ps if p.x1 <= gutter + 1)
            band_right.extend(p for p in ps if p.x1 > gutter + 1)
        else:
            flush()
            l.column, l.col_x0 = 0, left_edge
            ordered.append(l)
    flush()
    return ordered, True


def _repeated_keys(pages: list[list[Line]], heights: list[float]) -> set[str]:
    """Birden çok sayfada tekrar eden üst/alt bilgi metinleri."""
    if len(pages) < 2:
        return set()
    counts: Counter[str] = Counter()
    for lines, h in zip(pages, heights):
        seen = set()
        for ln in lines:
            key = re.sub(r"\s+", " ", ln.text).strip()
            if len(key) < 4 or _OPTION_OR_QUESTION_RE.match(key):
                continue
            in_margin = ln.y1 < h * _MARGIN_RATIO or ln.y0 > h * (1 - _MARGIN_RATIO)
            if (in_margin or len(key) >= 40) and key not in seen:
                counts[key] += 1
                seen.add(key)
    # Kenar boşluğundaki kısa metinler (ör. "2025-TYT/SOS") 2 sayfada tekrar etse bile
    # üst/alt bilgidir; uzun metinler (telif notu) için daha yüksek eşik aranır.
    long_threshold = max(2, int(len(pages) * 0.3))
    return {k for k, c in counts.items() if c >= (long_threshold if len(k) >= 40 else 2)}


PageCallback = Callable[[int, int, bool], None]  # (sayfa no, toplam sayfa, OCR yapılıyor mu)


def extract_document(
    file_id: str,
    file_name: str,
    data: bytes,
    on_page: PageCallback | None = None,
    use_ocr: bool = True,
) -> ExtractedDocument:
    """PDF'ten satırları çıkarır. Metinsiz (taranmış) sayfalar mümkünse OCR ile okunur."""
    with pymupdf.open(stream=data, filetype="pdf") as doc:
        ocr_pages: set[int] = set()
        unreadable: set[int] = set()
        raw_pages: list[list[tuple[Line, list[Line]]]] = []
        widths: list[float] = []
        heights: list[float] = []
        images: list[list[tuple]] = []
        rotated_total = 0
        for page in doc:
            textpage = None
            if ocr.needs_ocr(page):
                if use_ocr and ocr.ocr_available():
                    if on_page:
                        on_page(page.number + 1, doc.page_count, True)
                    textpage = ocr.ocr_textpage(page)
                if textpage is None:
                    unreadable.add(page.number + 1)
                else:
                    ocr_pages.add(page.number + 1)
            elif on_page:
                on_page(page.number + 1, doc.page_count, False)
            lines, rotated = _raw_lines(page, textpage)
            rotated_total += rotated
            raw_pages.append(lines)
            widths.append(page.rect.width)
            heights.append(page.rect.height)
            boxes = []
            for img in page.get_image_info():
                bbox = img.get("bbox")
                if bbox and (bbox[2] - bbox[0]) > 20 and (bbox[3] - bbox[1]) > 20:
                    boxes.append(tuple(bbox))
            images.append(boxes)
        page_count = doc.page_count

    repeated = _repeated_keys([[w for w, _ in r] for r in raw_pages], heights)
    removed = 0
    all_lines: list[Line] = []
    infos: list[PageInfo] = []
    for idx, (lines, w, h) in enumerate(zip(raw_pages, widths, heights)):
        keep = []
        for ln, ps in lines:
            key = re.sub(r"\s+", " ", ln.text).strip()
            in_margin = ln.y1 < h * _MARGIN_RATIO or ln.y0 > h * (1 - _MARGIN_RATIO)
            in_wide_margin = ln.y1 < h * 0.15 or ln.y0 > h * 0.85
            if key in repeated or (in_wide_margin and _PAGE_NUMBER_RE.match(key)) or (in_margin and _FOOTER_PHRASES.search(key)):
                removed += 1
                continue
            if _FOOTER_PHRASES.search(key) and len(key) < 200 and not _OPTION_OR_QUESTION_RE.match(key):
                removed += 1
                continue
            keep.append((ln, ps))
        ordered, two_col = _order_page(keep, w)
        all_lines.extend(ordered)
        has_text = bool(lines) and (idx + 1) not in unreadable
        infos.append(
            PageInfo(
                number=idx + 1,
                has_text=has_text,
                two_column=two_col,
                image_boxes=images[idx],
                ocr=(idx + 1) in ocr_pages,
                scanned=(idx + 1) in ocr_pages or (idx + 1) in unreadable,
            )
        )

    return ExtractedDocument(
        file_id=file_id,
        file_name=file_name,
        page_count=page_count,
        lines=all_lines,
        pages=infos,
        removed_repeated=removed,
        removed_rotated=rotated_total,
    )
