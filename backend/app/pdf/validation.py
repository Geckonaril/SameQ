"""Yüklenen PDF dosyalarının doğrulanması.

Dosya türü uzantıdan değil içerikten (imza + PyMuPDF ile açılabilme) kontrol edilir.
"""

from __future__ import annotations

import unicodedata
from dataclasses import dataclass

import pymupdf

from app.config import LIMITS


class PdfValidationError(Exception):
    """Kullanıcıya gösterilebilecek Türkçe mesaj taşıyan doğrulama hatası."""

    def __init__(self, file_name: str, message: str):
        super().__init__(message)
        self.file_name = file_name
        self.message = message


@dataclass
class ValidatedPdf:
    file_name: str
    data: bytes
    page_count: int


def safe_display_name(raw: str | None, index: int) -> str:
    """Dosya adını yalnızca görüntüleme için güvenli hale getirir.

    Dosya adı hiçbir zaman dosya sistemi yolu olarak kullanılmaz; burada yalnızca
    dizin parçaları ve kontrol karakterleri atılır.
    """
    name = (raw or "").replace("\\", "/").split("/")[-1]
    name = unicodedata.normalize("NFC", name)
    name = "".join(ch for ch in name if unicodedata.category(ch)[0] != "C").strip()
    if not name:
        name = f"dosya-{index + 1}.pdf"
    return name[:200]


def validate_pdf(file_name: str, data: bytes) -> ValidatedPdf:
    if len(data) == 0:
        raise PdfValidationError(file_name, "Dosya boş.")
    if len(data) > LIMITS.max_file_bytes:
        mb = LIMITS.max_file_bytes // (1024 * 1024)
        raise PdfValidationError(file_name, f"Dosya boyutu {mb} MB sınırını aşıyor.")
    # PDF imzası ilk 1024 bayt içinde olmalıdır.
    if b"%PDF-" not in data[:1024]:
        raise PdfValidationError(file_name, "Dosya geçerli bir PDF değil.")
    try:
        doc = pymupdf.open(stream=data, filetype="pdf")
    except Exception:
        raise PdfValidationError(file_name, "PDF açılamadı; dosya bozuk olabilir.")
    try:
        if doc.needs_pass or doc.is_encrypted:
            raise PdfValidationError(file_name, "PDF şifreli; şifresiz bir kopya yükleyin.")
        if doc.page_count == 0:
            raise PdfValidationError(file_name, "PDF'de sayfa bulunamadı.")
        if doc.page_count > LIMITS.max_pages:
            raise PdfValidationError(
                file_name, f"PDF {doc.page_count} sayfa; en fazla {LIMITS.max_pages} sayfa desteklenir."
            )
        return ValidatedPdf(file_name=file_name, data=data, page_count=doc.page_count)
    finally:
        doc.close()


def validate_file_count(count: int) -> None:
    if count < LIMITS.min_files or count > LIMITS.max_files:
        raise PdfValidationError(
            "", f"Bir analizde en az {LIMITS.min_files}, en fazla {LIMITS.max_files} PDF yükleyebilirsiniz."
        )
