"""PyMuPDF ile metin çıkarımı.

PDF içerik akışındaki metin sırası görsel okuma sırasıyla aynı olmayabilir
(örnek sınav dosyalarında şıklar soru metinlerinden sonra yazılmış). Bu yüzden
satırlar sayfadaki konumlarına göre (önce y, sonra x) yeniden sıralanır.

Not: İlk sürüm tek sütunlu düzenleri hedefler. Çok sütunlu düzen tespiti ve
OCR için `extract_document` tek giriş noktası olarak tutulmuştur.
"""

from __future__ import annotations

import re
from collections import Counter

import pymupdf

from app.models import ExtractedDocument, Line, PageInfo

_PAGE_NUMBER_RE = re.compile(r"^\s*(sayfa\s*)?\d{1,3}(\s*/\s*\d{1,3})?\s*$", re.IGNORECASE)
_MARGIN_RATIO = 0.06


def _page_lines(page: pymupdf.Page) -> list[Line]:
    raw = page.get_text("dict", flags=pymupdf.TEXTFLAGS_TEXT & ~pymupdf.TEXT_PRESERVE_IMAGES)
    lines: list[Line] = []
    for block in raw["blocks"]:
        if block.get("type") != 0:
            continue
        for ln in block["lines"]:
            text = "".join(span["text"] for span in ln["spans"])
            if not text.strip():
                continue
            x0, y0, x1, y1 = ln["bbox"]
            lines.append(Line(page=page.number + 1, x0=x0, y0=y0, x1=x1, y1=y1, text=text))
    return _merge_same_row(lines)


def _merge_same_row(lines: list[Line]) -> list[Line]:
    """Aynı satırda (benzer y) duran parçaları soldan sağa birleştirir."""
    lines.sort(key=lambda l: (round((l.y0 + l.y1) / 2), l.x0))
    merged: list[Line] = []
    for ln in lines:
        mid = (ln.y0 + ln.y1) / 2
        if merged:
            prev = merged[-1]
            prev_mid = (prev.y0 + prev.y1) / 2
            height = max(prev.y1 - prev.y0, 1.0)
            if abs(mid - prev_mid) < height * 0.4 and ln.x0 >= prev.x1 - 1:
                gap = " " if not prev.text.endswith(" ") and not ln.text.startswith(" ") else ""
                prev.text = prev.text + gap + ln.text
                prev.x1 = max(prev.x1, ln.x1)
                prev.y0 = min(prev.y0, ln.y0)
                prev.y1 = max(prev.y1, ln.y1)
                continue
        merged.append(Line(ln.page, ln.x0, ln.y0, ln.x1, ln.y1, ln.text))
    merged.sort(key=lambda l: (l.y0, l.x0))
    return merged


def _strip_running_headers(pages: list[list[Line]], heights: list[float]) -> list[list[Line]]:
    """Sayfa üst/alt kenarında tekrar eden başlık-altlık ve sayfa numaralarını atar."""
    margin_texts: Counter[str] = Counter()
    for lines, h in zip(pages, heights):
        seen = set()
        for ln in lines:
            if ln.y1 < h * _MARGIN_RATIO or ln.y0 > h * (1 - _MARGIN_RATIO):
                key = ln.text.strip()
                if key not in seen:
                    margin_texts[key] += 1
                    seen.add(key)
    repeated = {t for t, c in margin_texts.items() if c >= 2 and len(pages) >= 2}

    cleaned: list[list[Line]] = []
    for lines, h in zip(pages, heights):
        keep = []
        for ln in lines:
            in_margin = ln.y1 < h * _MARGIN_RATIO or ln.y0 > h * (1 - _MARGIN_RATIO)
            if in_margin and (ln.text.strip() in repeated or _PAGE_NUMBER_RE.match(ln.text)):
                continue
            keep.append(ln)
        cleaned.append(keep)
    return cleaned


def extract_document(file_id: str, file_name: str, data: bytes) -> ExtractedDocument:
    with pymupdf.open(stream=data, filetype="pdf") as doc:
        page_lines: list[list[Line]] = []
        heights: list[float] = []
        infos: list[PageInfo] = []
        for page in doc:
            lines = _page_lines(page)
            page_lines.append(lines)
            heights.append(page.rect.height)
            images = []
            for img in page.get_image_info():
                bbox = img.get("bbox")
                if bbox and (bbox[2] - bbox[0]) > 20 and (bbox[3] - bbox[1]) > 20:
                    images.append(tuple(bbox))
            infos.append(PageInfo(number=page.number + 1, has_text=bool(lines), image_boxes=images))
        page_count = doc.page_count

    page_lines = _strip_running_headers(page_lines, heights)
    all_lines = [ln for lines in page_lines for ln in lines]
    return ExtractedDocument(
        file_id=file_id, file_name=file_name, page_count=page_count, lines=all_lines, pages=infos
    )
