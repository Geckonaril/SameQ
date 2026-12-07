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
