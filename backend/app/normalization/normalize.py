"""Karşılaştırma için metin normalizasyonu.

Yalnızca anlamsız sunum farkları giderilir. Rakamlar, sayılar, matematiksel
operatörler ve birimler korunur. Orijinal metin ayrıca saklanır; normalize metin
sadece karşılaştırmada kullanılır.
"""

from __future__ import annotations

import re
import unicodedata

# PDF çıkarımında sık görülen görünmez / kontrol karakterleri
_INVISIBLE_RE = re.compile(r"[­​-‏⁠﻿]")
_WS_RE = re.compile(r"\s+")
# Satır sonunda kelime bölünmesi: "geliş-\ntirilen" -> "geliştirilen"
_HYPHEN_BREAK_RE = re.compile(r"(\w)-\s*\n\s*(\w)")
# Boşluk doldurma çizgileri: "----", "___", "…" ve satır sonunda bölünmüş hali "--- -"
_BLANK_RE = re.compile(r"(?:[-_–—]\s*){3,}|(?:\.\s*){4,}|…+")
# Madde imleri yalnızca sunumdur
_BULLET_RE = re.compile(r"[•●▪◦■□►‣∙·]\s*")
_QUOTE_MAP = str.maketrans({"‘": "'", "’": "'", "‚": "'", "“": '"', "”": '"', "„": '"', "«": '"', "»": '"', "–": "-", "—": "-", "−": "-", "×": "x"})
_PUNCT_RE = re.compile(r"[^\w\s+\-*/=<>%^().,]", re.UNICODE)
_NUMBER_RE = re.compile(r"\d+(?:[.,]\d+)*")


def turkish_lower(text: str) -> str:
    """Türkçe'ye uygun küçük harf dönüşümü (I -> ı, İ -> i)."""
    return text.replace("I", "ı").replace("İ", "i").lower()


def normalize_text(text: str) -> str:
    """Karşılaştırma için normalize edilmiş metin (noktalama korunur)."""
    if not text:
        return ""
    t = unicodedata.normalize("NFKC", text)
    t = _INVISIBLE_RE.sub("", t)
    # Kontrol ve özel kullanım (ör. sembol yazı tipindeki madde imi \uf0b7) karakterleri
    t = "".join(ch for ch in t if ch in "\n\t" or unicodedata.category(ch)[0] != "C")
    t = _HYPHEN_BREAK_RE.sub(r"\1\2", t)
    t = t.translate(_QUOTE_MAP)
    t = _BULLET_RE.sub(" ", t)
    t = _BLANK_RE.sub(" ___ ", t)
    t = turkish_lower(t)
    # Noktalama etrafındaki boşluk farklarını eşitle: "a , b" == "a, b"
    t = re.sub(r"\s+([,.;:!?)\]])", r"\1", t)
    t = re.sub(r"([(\[])\s+", r"\1", t)
    t = _WS_RE.sub(" ", t).strip()
    return t


def tokens(normalized: str) -> list[str]:
    """Noktalamadan arındırılmış kelime listesi.

    Sayılar bütün olarak korunur ("3,5" tek token). Matematik operatörleri ayrı
    token olarak kalır; böylece "25 + 30" ile "25 - 30" farklı kalır.
    """
    out: list[str] = []
    for raw in re.findall(r"\d+(?:[.,]\d+)*|\w+|[+\-*/=<>%^]", normalized, re.UNICODE):
        out.append(raw)
    return out


def extract_numbers(text: str) -> list[str]:
    """Metindeki sayıları sırasıyla döndürür (normalize biçimde, örn. '3,5' -> '3.5')."""
    nums = []
    for m in _NUMBER_RE.findall(unicodedata.normalize("NFKC", text)):
        nums.append(_canonical_number(m))
    return nums


def _canonical_number(raw: str) -> str:
    # "1.000" (binlik) ve "3,5" (ondalık) gibi Türkçe yazımları kaba biçimde eşitle
    if re.fullmatch(r"\d{1,3}(?:\.\d{3})+", raw):
        return raw.replace(".", "")
    return raw.replace(",", ".")
