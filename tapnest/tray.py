"""Menü çubuğu simgesi (yalnızca macOS).

Sunucu ana iş parçacığında kalmak zorunda (macOS klavye API'si), simge de ana iş parçacığı
ister; bu yüzden simge aynı uygulamanın ayrı bir alt süreci olarak çalışır.
"""
from __future__ import annotations

import os
import signal
import subprocess
import sys
import webbrowser


def wanted(show: bool, hide: bool) -> bool:
    if sys.platform != "darwin" or hide:
        return False
    return show or bool(getattr(sys, "frozen", False))


def child_command(port: int, parent: int) -> list[str]:
    base = [sys.executable] if getattr(sys, "frozen", False) else [sys.executable, "-m", "tapnest"]
    return [*base, "--tray", str(port), "--parent", str(parent)]


def start(port: int) -> subprocess.Popen | None:
    try:
        return subprocess.Popen(child_command(port, os.getpid()))
    except OSError:
        return None


def run(port: int, parent: int | None) -> None:
    import rumps

    from tapnest import autostart
    from tapnest.editor import lan_addresses

    editor = f"http://localhost:{port}/editor"

    def copy(item: rumps.MenuItem) -> None:
        subprocess.run(["/usr/bin/pbcopy"], input=item.title.strip().encode(), check=False)
        rumps.notification("TapNest", "Adres kopyalandı", item.title.strip())

    def toggle(item: rumps.MenuItem) -> None:
        try:
            autostart.disable() if item.state else autostart.enable(port)
        except (OSError, RuntimeError) as error:
            rumps.alert("TapNest", str(error))
        item.state = autostart.enabled()

    def quit_all(_: rumps.MenuItem) -> None:
        if parent:
            try:
                os.kill(parent, signal.SIGTERM)  # sunucu temiz kapansın
            except ProcessLookupError:
                pass
        rumps.quit_application()

    app = rumps.App("TapNest", title="🪺", quit_button=None)
    startup = rumps.MenuItem("Oturum açılınca başlat", callback=toggle)
    startup.state = autostart.enabled()
    addresses = [rumps.MenuItem(f"  {url}", callback=copy) for url in lan_addresses(port)]
    app.menu = [
        rumps.MenuItem("Ayarları aç", callback=lambda _: webbrowser.open(editor)),
        None, "Telefon/tablet adresi (kopyalamak için tıkla):", *addresses,
        None, startup, None, rumps.MenuItem("TapNest'ten çık", callback=quit_all),
    ]

    @rumps.timer(2)
    def watch_parent(_) -> None:
        if parent and os.getppid() != parent:  # sunucu kapandı
            rumps.quit_application()

    app.run()
