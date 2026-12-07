"""SameQ.app içindeki ikili dosyaların istediği en düşük macOS sürümünü denetler.

Kullanım (macOS, backend klasöründe):  python packaging/mac_minos_denetle.py dist/SameQ.app 11
Bir dosya belirtilen sürümden yenisini istiyorsa 1 ile çıkar.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path


def minos(path: Path) -> tuple[int, ...] | None:
    try:
        out = subprocess.run(["otool", "-l", str(path)], capture_output=True, text=True, check=False).stdout
    except OSError:
        return None
    m = re.search(r"LC_BUILD_VERSION.*?\n\s*minos ([\d.]+)", out, re.S) or re.search(
        r"LC_VERSION_MIN_MACOSX.*?\n\s*version ([\d.]+)", out, re.S
    )
    return tuple(int(x) for x in m.group(1).split(".")) if m else None


def main() -> int:
    app, limit = Path(sys.argv[1]), int(sys.argv[2])
    worst: list[tuple[tuple[int, ...], Path]] = []
    for f in app.rglob("*"):
        if f.is_file() and not f.is_symlink() and (f.suffix in {".so", ".dylib"} or f.stat().st_mode & 0o111):
            v = minos(f)
            if v:
                worst.append((v, f))
    worst.sort(reverse=True)
    for v, f in worst[:5]:
        print(".".join(map(str, v)), f.relative_to(app))
    bad = [(v, f) for v, f in worst if v[0] > limit]
    if bad:
        print(f"macOS {limit} sınırını aşan {len(bad)} dosya var.")
        return 1
    print(f"Tüm ikili dosyalar macOS {limit} ve sonrasında çalışır.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
