"""Testler için sentetik PDF üretimi (PyMuPDF HTML kutusu; Türkçe karakter destekli)."""

from __future__ import annotations

import html

import pymupdf


def make_pdf(pages: list[list[tuple[int, str]]]) -> bytes:
    """Her sayfa (girinti_px, metin) satırlarından oluşur."""
    doc = pymupdf.open()
    for lines in pages:
        page = doc.new_page()
        if lines:
            body = "".join(
                f'<p style="margin:0 0 6px {indent}px">{html.escape(text)}</p>' for indent, text in lines
            )
            page.insert_htmlbox(pymupdf.Rect(50, 50, 545, 800), body)
    data = doc.tobytes()
    doc.close()
    return data


def question_lines(number_label: str, stem: str, options: list[str], option_fmt: str = "{L}) {T}") -> list[tuple[int, str]]:
    lines = [(0, f"{number_label} {stem}")]
    for i, opt in enumerate(options):
        lines.append((20, option_fmt.format(L=chr(65 + i), l=chr(97 + i), T=opt)))
    return lines


def make_two_column_pdf(pages: list[tuple[list[tuple[int, str]], list[tuple[int, str]]]], header: str = "", footer: str = "", side_note: str = "") -> bytes:
    """ÖSYM kitapçıklarına benzer iki sütunlu sayfalar: üst/alt bilgi ve kenarda dikey not."""
    doc = pymupdf.open()
    for left, right in pages:
        page = doc.new_page(width=595, height=842)
        for rect, lines in ((pymupdf.Rect(40, 70, 285, 780), left), (pymupdf.Rect(310, 70, 555, 780), right)):
            if lines:
                body = "".join(f'<p style="margin:0 0 6px {indent}px">{html.escape(text)}</p>' for indent, text in lines)
                page.insert_htmlbox(rect, body)
        if header:
            page.insert_htmlbox(pymupdf.Rect(40, 20, 300, 45), f"<p>{html.escape(header)}</p>")
        if footer:
            page.insert_htmlbox(pymupdf.Rect(200, 800, 400, 830), f"<p>{html.escape(footer)}</p>")
        if side_note:
            page.insert_htmlbox(pymupdf.Rect(560, 100, 590, 700), f"<p>{html.escape(side_note)}</p>", rotate=90)
    data = doc.tobytes()
    doc.close()
    return data


def make_scanned_pdf(pdf: bytes, dpi: int = 200) -> bytes:
    """Metinli bir PDF'in taranmış kopyası: her sayfa yalnızca gri tonlu bir görseldir."""
    src = pymupdf.open(stream=pdf, filetype="pdf")
    out = pymupdf.open()
    for page in src:
        pix = page.get_pixmap(dpi=dpi, colorspace=pymupdf.csGRAY)
        new = out.new_page(width=page.rect.width, height=page.rect.height)
        new.insert_image(new.rect, pixmap=pix)
    data = out.tobytes(deflate=True)
    src.close()
    out.close()
    return data
