# PyInstaller tanımı: tek dosyalık SameQ.exe
#
# Derleme (backend klasöründe, önce frontend derlenmiş olmalı):
#   pyinstaller --noconfirm --clean packaging/sameq.spec
# Çıktı: backend/dist/SameQ.exe

from pathlib import Path

from PyInstaller.utils.hooks import collect_submodules

ROOT = Path(SPECPATH).resolve().parent          # backend/
FRONTEND_DIST = ROOT.parent / "frontend" / "dist"
if not (FRONTEND_DIST / "index.html").is_file():
    raise SystemExit("frontend/dist bulunamadı: önce 'npm run build' çalıştırın.")

hiddenimports = (
    collect_submodules("uvicorn")
    + collect_submodules("app")
    + ["multipart", "python_multipart"]
)

a = Analysis(
    [str(ROOT / "launcher.py")],
    pathex=[str(ROOT)],
    datas=[(str(FRONTEND_DIST), "frontend_dist")],
    hiddenimports=hiddenimports,
    excludes=["pytest", "evaluation", "tests", "uvloop", "watchfiles", "httptools", "websockets",
              "pymupdf4llm", "pymupdf_layout", "matplotlib", "PIL", "tkinter.test",
              "pandas", "lxml", "yaml", "mypy", "IPython"],
    noarchive=False,
)
pyz = PYZ(a.pure)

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
