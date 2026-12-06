"""Menü çubuğu simgesi (yalnızca macOS).

Sunucu ana iş parçacığında kalmak zorunda (macOS klavye API'si), simge de ana iş parçacığı
ister; bu yüzden simge aynı uygulamanın ayrı bir alt süreci olarak çalışır.
"""
from __future__ import annotations

import os
import signal
import subprocess
import sys


def wanted(show: bool, hide: bool) -> bool:
    if sys.platform != "darwin" or hide:
        return False
    return show or bool(getattr(sys, "frozen", False))


def _self() -> list[str]:
    return [sys.executable] if getattr(sys, "frozen", False) else [sys.executable, "-m", "tapnest"]


def child_command(port: int, parent: int, open_window: bool = False) -> list[str]:
    command = [*_self(), "--tray", str(port), "--parent", str(parent)]
    return [*command, "--open-window"] if open_window else command


def window_command(port: int) -> list[str]:
    return [*_self(), "--window", str(port)]


def start(port: int, open_window: bool = False) -> subprocess.Popen | None:
    try:
        return subprocess.Popen(child_command(port, os.getpid(), open_window))
    except OSError:
        return None


def run(port: int, parent: int | None, open_window: bool = False) -> None:
    import rumps

    from tapnest import autostart
    from tapnest.editor import lan_addresses

    window: list[subprocess.Popen] = []

    def show_window(_=None) -> None:
        """Ayar penceresini açar; zaten açıksa öne getirir."""
        if window and window[0].poll() is None:
            from AppKit import NSApplicationActivateIgnoringOtherApps, NSRunningApplication
            found = NSRunningApplication.runningApplicationWithProcessIdentifier_(window[0].pid)
            if found:
                found.activateWithOptions_(NSApplicationActivateIgnoringOtherApps)
            return
        window[:] = [subprocess.Popen(window_command(port))]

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
        for process in window:
            process.terminate()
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
        rumps.MenuItem("Ayarları aç", callback=show_window),
        None, "Telefon/tablet adresi (kopyalamak için tıkla):", *addresses,
        None, startup, None, rumps.MenuItem("TapNest'ten çık", callback=quit_all),
    ]

    @rumps.timer(2)
    def watch_parent(_) -> None:
        if parent and os.getppid() != parent:  # sunucu kapandı
            rumps.quit_application()

    if open_window:
        opener = rumps.Timer(lambda timer: (timer.stop(), show_window()), 1)
        opener.start()
    app.run()
