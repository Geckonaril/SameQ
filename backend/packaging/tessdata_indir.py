"""OCR için Türkçe dil verisini (tur.traineddata) indirir.

Kullanım (backend klasöründe):
    python packaging/tessdata_indir.py

Dosya `backend/tessdata/` klasörüne yazılır (depoya eklenmez). Paketleme sırasında
uygulamanın içine gömülür. Kaynak: tesseract-ocr/tessdata_fast 4.1.0 (Apache 2.0).
Dosyanın SHA-256 özeti doğrulanır.
"""

from __future__ import annotations

import hashlib
import sys
import urllib.request
from pathlib import Path

URL = "https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/4.1.0/tur.traineddata"
SHA256 = "7393381111e1152420fc4092cb44eef4237580d21b92bf30d7d221aad192c6b7"
TARGET = Path(__file__).resolve().parents[1] / "tessdata" / "tur.traineddata"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    # Windows konsolu (cp1252) Türkçe karakterleri yazamaz.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    if TARGET.is_file() and _sha256(TARGET) == SHA256:
        print(f"Zaten var: {TARGET}")
        return 0
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    tmp = TARGET.with_suffix(".indiriliyor")
    print(f"İndiriliyor: {URL}")
    with urllib.request.urlopen(URL, timeout=120) as resp, open(tmp, "wb") as out:
        out.write(resp.read())
    digest = _sha256(tmp)
    if digest != SHA256:
        tmp.unlink()
        print(f"SHA-256 uyuşmuyor: {digest}", file=sys.stderr)
        return 1
    tmp.replace(TARGET)
    print(f"Kaydedildi: {TARGET} ({TARGET.stat().st_size // 1024} KB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
