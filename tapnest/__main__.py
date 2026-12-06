"""python -m tapnest"""
from __future__ import annotations

import argparse
import asyncio
import logging
import signal
import subprocess
import sys
import webbrowser

from aiohttp import web

from tapnest import autostart, tray, window
from tapnest.auth import Auth
from tapnest.backends import get_backend
from tapnest.config import ConfigStore, default_home
from tapnest.editor import lan_addresses
from tapnest.server import create_app


async def serve(port: int, open_browser: bool, show_tray: bool = False) -> int:
    store = ConfigStore()
    backend = get_backend(store)
    runner = web.AppRunner(create_app(store, Auth(store), backend), access_log=None,
                           shutdown_timeout=2)
    await runner.setup()
    try:
        try:
            await web.TCPSite(runner, "0.0.0.0", port).start()
        except OSError:
            print(f"Port {port} kullanımda. TapNest zaten açık olabilir; "
                  "ya da --port ile başka bir port seçin.")
            if open_browser:
                if show_tray:  # uygulama zaten açık: ayar penceresini göster
                    subprocess.Popen(tray.window_command(port))
                else:
                    webbrowser.open(f"http://localhost:{port}/editor")
            return 1
        editor = f"http://localhost:{port}/editor"
        print(f"TapNest çalışıyor.\n\nAyar sayfası (bu bilgisayarda): {editor}")
        print("Telefon/tablet adresi:")
        for url in lan_addresses(port):
            print(f"  {url}")
        for warning in backend.warnings():
            print(f"\nUyarı: {warning}")
        print("\nKapatmak için Ctrl+C.", flush=True)
        icon = tray.start(port, open_window=open_browser) if show_tray else None
        if open_browser and not show_tray:
            webbrowser.open(editor)
        stop = asyncio.Event()
        if sys.platform != "win32":  # simge menüsünden çıkış SIGTERM yollar
            for name in ("SIGINT", "SIGTERM"):
                asyncio.get_running_loop().add_signal_handler(getattr(signal, name), stop.set)
        try:
            await stop.wait()
        finally:
            if icon:
                icon.terminate()
    finally:
        await runner.cleanup()
    return 0


def ensure_streams() -> None:
    """Penceresiz çalışırken (pythonw) çıktıyı günlük dosyasına yönlendirir."""
    if sys.stdout is not None and sys.stderr is not None:
        return
    home = default_home()
    home.mkdir(parents=True, exist_ok=True)
    log = open(home / "tapnest.log", "a", encoding="utf-8", buffering=1)
    sys.stdout = sys.stdout or log
    sys.stderr = sys.stderr or log


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="tapnest")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-browser", action="store_true", help="ayar sayfasını açma")
    parser.add_argument("--no-tray", action="store_true", help="menü çubuğu simgesini gösterme")
    parser.add_argument("--tray-icon", action="store_true", help="kaynaktan çalışırken de simge göster")
    parser.add_argument("--tray", type=int, help=argparse.SUPPRESS)
    parser.add_argument("--open-window", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--window", type=int, help=argparse.SUPPRESS)
    parser.add_argument("--parent", type=int, help=argparse.SUPPRESS)
    parser.add_argument("--autostart", choices=("on", "off"),
                        help="oturum açılınca başlatmayı aç/kapat")
    ensure_streams()
    args = parser.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")  # eski Windows konsolları
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s: %(message)s")
    if args.tray:
        tray.run(args.tray, args.parent, args.open_window)
        return 0
    if args.window:
        window.run(args.window)
        return 0
    if args.autostart:
        try:
            if args.autostart == "on":
                autostart.enable(args.port)
                print("TapNest başlatıldı; oturum açınca kendiliğinden çalışacak.")
            else:
                autostart.disable()
                print("Otomatik başlatma kapatıldı.")
        except (OSError, RuntimeError) as error:
            print(error)
            return 1
        return 0
    try:
        return asyncio.run(serve(args.port, not args.no_browser,
                                  tray.wanted(args.tray_icon, args.no_tray)))
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":
    sys.exit(main())
