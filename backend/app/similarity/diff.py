"""İki metin arasındaki farkları kelime düzeyinde işaretler (arayüzde vurgulamak için)."""

from __future__ import annotations

import difflib
import re

from app.normalization.normalize import normalize_text

_TOKEN_RE = re.compile(r"\s+|[^\s]+")


def word_diff(a: str, b: str) -> tuple[list[dict], list[dict]]:
    """Orijinal metinleri parça listesine böler: [{"text": ..., "changed": bool}].

    Karşılaştırma normalize edilmiş kelimeler üzerinden yapılır, gösterim ise
    orijinal kelimelerle; böylece boşluk/satır sonu farkları vurgulanmaz.
    """
    a_parts = _TOKEN_RE.findall(a or "")
    b_parts = _TOKEN_RE.findall(b or "")
    a_words = [(i, p) for i, p in enumerate(a_parts) if not p.isspace()]
    b_words = [(i, p) for i, p in enumerate(b_parts) if not p.isspace()]
    a_keys = [normalize_text(p) for _, p in a_words]
    b_keys = [normalize_text(p) for _, p in b_words]

    a_changed = [True] * len(a_words)
    b_changed = [True] * len(b_words)
    matcher = difflib.SequenceMatcher(a=a_keys, b=b_keys, autojunk=False)
    for block in matcher.get_matching_blocks():
        for k in range(block.size):
            a_changed[block.a + k] = False
            b_changed[block.b + k] = False

    return _segments(a_parts, a_words, a_changed), _segments(b_parts, b_words, b_changed)


def _segments(parts: list[str], words: list[tuple[int, str]], changed: list[bool]) -> list[dict]:
    flag_by_index = {idx: changed[k] for k, (idx, _) in enumerate(words)}
    segments: list[dict] = []
    for i, part in enumerate(parts):
        if part.isspace():
            part = " "
            flag = segments[-1]["changed"] if segments else False
            # Boşluk, iki değişen kelimenin arasındaysa değişmiş sayılır
            nxt = next((flag_by_index[j] for j in range(i + 1, len(parts)) if j in flag_by_index), False)
            flag = flag and nxt
        else:
            flag = flag_by_index[i]
        if segments and segments[-1]["changed"] == flag:
            segments[-1]["text"] += part
        else:
            segments.append({"text": part, "changed": flag})
    return segments
