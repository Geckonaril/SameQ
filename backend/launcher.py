"""SameQ masaüstü başlatıcısı.

Paketlenmiş `SameQ.exe` (Windows) ve `SameQ.app` (macOS) bu dosyayla başlar:
1. Yerel sunucuyu yalnızca bu bilgisayardan erişilebilir adreste (127.0.0.1) başlatır.
2. Varsayılan tarayıcıda arayüzü açar.
3. Küçük bir "SameQ çalışıyor" penceresi gösterir; pencere kapanınca sunucu da kapanır.

SameQ zaten açıksa ikinci kopya başlatılmaz; yalnızca tarayıcı açılır.

Komut satırı (geliştirme / doğrulama için):
    python launcher.py              # normal çalışma
    python launcher.py --no-browser # tarayıcı açmadan
    python launcher.py --selftest   # sunucuyu başlat, sağlık kontrolü yap, çık (0 = başarılı)
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import socket
import sys
import threading
import time
import urllib.request
import webbrowser
from pathlib import Path

HOST = "127.0.0.1"
PREFERRED_PORT = 8765
APP_TITLE = "SameQ"
IS_MAC = sys.platform == "darwin"
FONT = "Helvetica Neue" if IS_MAC else "Segoe UI"


def _log_dir() -> Path:
    override = os.environ.get("SAMEQ_LOG_DIR")
    if override:
        path = Path(override)
    elif IS_MAC:
        path = Path.home() / "Library" / "Logs" / "SameQ"
    else:
        base = os.environ.get("LOCALAPPDATA") or os.path.join(Path.home(), ".local", "share")
        path = Path(base) / "SameQ"
    path.mkdir(parents=True, exist_ok=True)
    return path


def _setup_logging() -> Path:
    # Pencereli (konsolsuz) exe'de stdout/stderr yoktur; yazma girişimleri çökmesin.
    if sys.stdout is None:
        sys.stdout = open(os.devnull, "w")
    if sys.stderr is None:
        sys.stderr = open(os.devnull, "w")
    log_file = _log_dir() / "sameq.log"
    logging.basicConfig(
        filename=log_file,
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        encoding="utf-8",
        force=True,
    )
    return log_file


def _is_sameq(port: int) -> bool:
    try:
        with urllib.request.urlopen(f"http://{HOST}:{port}/api/health", timeout=1) as r:
            return json.load(r).get("status") == "ok"
    except Exception:
        return False


def _port_free(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        try:
            s.bind((HOST, port))
            return True
        except OSError:
            return False


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind((HOST, 0))
        return s.getsockname()[1]


def _start_server(port: int):
    import uvicorn

    from app.main import app

    config = uvicorn.Config(
        app, host=HOST, port=port, log_config=None, access_log=False, loop="asyncio", http="h11", ws="none"
    )
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, name="sameq-server", daemon=True)
    thread.start()
    deadline = time.time() + 30
    while time.time() < deadline:
        if server.started:
            return server, thread
        if not thread.is_alive():
            break
        time.sleep(0.05)
    raise RuntimeError("Sunucu başlatılamadı.")


def _selftest(port: int) -> int:
    with urllib.request.urlopen(f"http://{HOST}:{port}/api/health", timeout=5) as r:
        ok = json.load(r).get("status") == "ok"
    with urllib.request.urlopen(f"http://{HOST}:{port}/", timeout=5) as r:
        page = r.read().decode("utf-8", "replace")
    ui = "<div id=\"root\">" in page
    from app.extraction import ocr

    # Paketlenmiş uygulamada OCR çalışmalı (dil verisi pakette olmalı).
    ocr_works = ocr.self_check()
    ocr_ok = ocr_works or not getattr(sys, "frozen", False)
    print(f"health={'ok' if ok else 'FAIL'} ui={'ok' if ui else 'YOK'} ocr={'ok' if ocr_works else 'YOK'}")
    return 0 if ok and ui and ocr_ok else 1


def _show_window(url: str, on_close) -> None:
    try:
        import tkinter as tk
    except Exception:  # tkinter yoksa pencere olmadan çalış
        logging.warning("tkinter bulunamadı; pencere gösterilmiyor")
        try:
            while True:
                time.sleep(3600)
        except KeyboardInterrupt:
            on_close()
        return

    root = tk.Tk()
    root.title(APP_TITLE)
    root.resizable(False, False)
    root.configure(padx=20, pady=16)

    tk.Label(root, text="SameQ çalışıyor", font=(FONT, 13 if IS_MAC else 12, "bold")).pack(anchor="w")
    tk.Label(
        root,
        text="Uygulama tarayıcınızda açıldı. Kullanırken bu pencereyi açık tutun;\n"
        "işiniz bitince \"Kapat\" düğmesine basın.",
        justify="left",
        font=(FONT, 12 if IS_MAC else 9),
    ).pack(anchor="w", pady=(6, 4))
    tk.Label(root, text=url, fg="#0f4c5c", font=(FONT, 12 if IS_MAC else 9)).pack(anchor="w", pady=(0, 12))

    buttons = tk.Frame(root)
    buttons.pack(anchor="e")

    def close() -> None:
        on_close()
        root.destroy()

    tk.Button(buttons, text="Tarayıcıda aç", width=14, command=lambda: webbrowser.open(url)).pack(side="left", padx=(0, 8))
    tk.Button(buttons, text="Kapat", width=10, command=close).pack(side="left")
    root.protocol("WM_DELETE_WINDOW", close)
    if IS_MAC:
        # Cmd+Q ve Dock menüsündeki "Çık" da sunucuyu düzgün kapatsın.
        root.createcommand("::tk::mac::Quit", close)
        root.lift()
        root.attributes("-topmost", True)
        root.after(500, lambda: root.attributes("-topmost", False))
    root.mainloop()


def _error_box(message: str) -> None:
    try:
        import tkinter as tk
        from tkinter import messagebox

        r = tk.Tk()
        r.withdraw()
        messagebox.showerror(APP_TITLE, message)
        r.destroy()
    except Exception:
        print(message, file=sys.stderr)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="SameQ")
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--selftest", action="store_true")
    parser.add_argument("--port", type=int, default=None)
    args = parser.parse_args(argv)

    log_file = _setup_logging()

    if not args.selftest and args.port is None and _is_sameq(PREFERRED_PORT):
        # SameQ zaten açık: ikinci kopya yerine mevcut olanı göster
        webbrowser.open(f"http://{HOST}:{PREFERRED_PORT}/")
        return 0

    port = args.port or (PREFERRED_PORT if _port_free(PREFERRED_PORT) else _free_port())
    try:
        server, thread = _start_server(port)
    except Exception:
        logging.exception("Sunucu başlatılamadı")
        _error_box(f"SameQ başlatılamadı. Ayrıntılar: {log_file}")
        return 1

    url = f"http://{HOST}:{port}/"
    logging.info("SameQ %s adresinde çalışıyor", url)

    def stop() -> None:
        server.should_exit = True
        thread.join(timeout=5)

    if args.selftest:
        try:
            return _selftest(port)
        finally:
            stop()

    if not args.no_browser:
        webbrowser.open(url)
    _show_window(url, stop)
    return 0


if __name__ == "__main__":
    sys.exit(main())
