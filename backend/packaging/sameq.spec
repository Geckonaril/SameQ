# PyInstaller tanımı
#
# Windows: tek dosyalık SameQ.exe
# macOS:   SameQ.app (klasör paketi; macOS tek dosyalık .app'i desteklemez)
#
# Derleme (backend klasöründe; önce frontend derlenmiş ve OCR dil verisi indirilmiş olmalı):
#   python packaging/tessdata_indir.py
#   pyinstaller --noconfirm --clean packaging/sameq.spec
# Çıktı: backend/dist/SameQ.exe veya backend/dist/SameQ.app

import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_submodules

ROOT = Path(SPECPATH).resolve().parent          # backend/
FRONTEND_DIST = ROOT.parent / "frontend" / "dist"
if not (FRONTEND_DIST / "index.html").is_file():
    raise SystemExit("frontend/dist bulunamadı: önce 'npm run build' çalıştırın.")
TESSDATA = ROOT / "tessdata"
if not (TESSDATA / "tur.traineddata").is_file():
    raise SystemExit("OCR dil verisi yok: önce 'python packaging/tessdata_indir.py' çalıştırın.")
IS_MAC = sys.platform == "darwin"

hiddenimports = (
    collect_submodules("uvicorn")
    + collect_submodules("app")
    + ["multipart", "python_multipart"]
)

a = Analysis(
    [str(ROOT / "launcher.py")],
    pathex=[str(ROOT)],
    datas=[(str(FRONTEND_DIST), "frontend_dist"), (str(TESSDATA), "tessdata")],
    hiddenimports=hiddenimports,
    excludes=["pytest", "evaluation", "tests", "uvloop", "watchfiles", "httptools", "websockets",
              "pymupdf4llm", "pymupdf_layout", "matplotlib", "PIL", "tkinter.test",
              "pandas", "numpy", "lxml", "yaml", "mypy", "IPython"],
    noarchive=False,
)
pyz = PYZ(a.pure)

if IS_MAC:
    exe = EXE(
        pyz,
        a.scripts,
        [],
        exclude_binaries=True,
        name="SameQ",
        console=False,
        upx=False,
        argv_emulation=False,
    )
    coll = COLLECT(exe, a.binaries, a.datas, name="SameQ", upx=False)
    app = BUNDLE(
        coll,
        name="SameQ.app",
        icon=str(ROOT / "packaging" / "sameq.ico"),  # Pillow kuruluysa .icns'e çevrilir
        bundle_identifier="io.github.geckonaril.sameq",
        info_plist={
            "CFBundleDisplayName": "SameQ",
            "CFBundleShortVersionString": "0.1.0",
            "NSHighResolutionCapable": True,
            "LSMinimumSystemVersion": "11.0",
        },
    )
else:
    exe = EXE(
        pyz,
        a.scripts,
        a.binaries,
        a.datas,
        [],
        name="SameQ",
        console=False,            # siyah komut penceresi açılmaz
        icon=str(ROOT / "packaging" / "sameq.ico"),
        upx=False,                # UPX bazı antivirüslerde yanlış alarm üretir
        runtime_tmpdir=None,
    )
