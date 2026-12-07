"""Taranmış sayfalar için OCR.

PyMuPDF, Tesseract OCR motorunu kendi içinde taşır; ayrıca bir program kurmak
gerekmez. Yalnızca dil verisi (`tur.traineddata`) gerekir. Dil verisi şu sırayla
aranır:

1. `SAMEQ_TESSDATA` ortam değişkeni,
2. paketlenmiş uygulamanın içindeki `tessdata` klasörü,
3. geliştirmede `backend/tessdata` (`python packaging/tessdata_indir.py` ile indirilir),
4. sistemde kurulu Tesseract'ın `TESSDATA_PREFIX` klasörü.

Dil verisi bulunamazsa OCR devre dışı kalır ve metinsiz sayfalar eskisi gibi
uyarıyla analiz dışında bırakılır.
"""

from __future__ import annotations

import logging
import os
import sys
from functools import lru_cache
from pathlib import Path

import pymupdf

log = logging.getLogger(__name__)

OCR_LANGUAGE = "tur"
OCR_DPI = 300
# Bu kadar karakterden az seçilebilir metni olan sayfa "taranmış" sayılır.
MIN_TEXT_CHARS = 20


def _candidates() -> list[Path]:
    out: list[Path] = []
    env = os.environ.get("SAMEQ_TESSDATA")
    if env:
        out.append(Path(env))
    bundle = getattr(sys, "_MEIPASS", None)
    if bundle:
        out.append(Path(bundle) / "tessdata")
    out.append(Path(__file__).resolve().parents[2] / "tessdata")
    prefix = os.environ.get("TESSDATA_PREFIX")
    if prefix:
        out.append(Path(prefix))
    return out


@lru_cache(maxsize=1)
def tessdata_dir() -> str | None:
    """Türkçe dil verisinin bulunduğu klasör; yoksa None."""
    for path in _candidates():
        if (path / f"{OCR_LANGUAGE}.traineddata").is_file():
            return str(path)
    try:  # sistemde kurulu Tesseract
        found = pymupdf.get_tessdata()
    except Exception:  # Tesseract kurulu değil
        found = None
    if found and (Path(found) / f"{OCR_LANGUAGE}.traineddata").is_file():
        return str(found)
    log.info("OCR dil verisi bulunamadı; taranmış sayfalar okunmayacak.")
    return None


def ocr_available() -> bool:
    return tessdata_dir() is not None


def needs_ocr(page: pymupdf.Page) -> bool:
    """Sayfada neredeyse hiç seçilebilir metin yoksa ve görsel varsa OCR gerekir."""
    text = page.get_text("text").strip()
    if len(text) >= MIN_TEXT_CHARS:
        return False
    return bool(page.get_images(full=False))


def ocr_textpage(page: pymupdf.Page) -> pymupdf.TextPage | None:
    """Sayfanın OCR ile oluşturulmuş metin katmanı; OCR yoksa veya hata olursa None."""
    tessdata = tessdata_dir()
    if tessdata is None:
        return None
    try:
        return page.get_textpage_ocr(language=OCR_LANGUAGE, dpi=OCR_DPI, full=True, tessdata=tessdata)
    except Exception:
        log.exception("Sayfa %s OCR ile okunamadı", page.number + 1)
        return None


def self_check() -> bool:
    """OCR'nin gerçekten çalıştığını küçük bir taranmış sayfayla doğrular (paket testi için)."""
    if not ocr_available():
        return False
    try:
        src = pymupdf.open()
        page = src.new_page(width=300, height=100)
        page.insert_text((20, 60), "Soru 2025", fontsize=28)
        pix = page.get_pixmap(dpi=150)
        scan = pymupdf.open()
        sp = scan.new_page(width=300, height=100)
        sp.insert_image(sp.rect, pixmap=pix)
        tp = ocr_textpage(sp)
        return tp is not None and "2025" in sp.get_text(textpage=tp)
    except Exception:
        log.exception("OCR öz denetimi başarısız")
        return False
