"""Oturum açılınca TapNest'i kendiliğinden başlatma."""
from __future__ import annotations

import os
import plistlib
import subprocess
import sys
import time
from pathlib import Path
from typing import Callable

from tapnest.config import default_home

LABEL = "com.tapnest"
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"


def _arguments(python: str, port: int) -> list[str]:
    if getattr(sys, "frozen", False):  # paketlenmiş uygulamada python yok, uygulamanın kendisi var
        return [python, "--no-browser", "--port", str(port)]
    return [python, "-m", "tapnest", "--no-browser", "--port", str(port)]


def _run(args: list[str]) -> int:
    return subprocess.run(args, capture_output=True).returncode


def _agents() -> Path:
    return Path.home() / "Library" / "LaunchAgents"


def enable_mac(port: int, python: str, home: Path, agents: Path,
               run: Callable[[list[str]], int] = _run, uid: int | None = None,
               wait: Callable[[float], None] = time.sleep) -> None:
    uid = os.getuid() if uid is None else uid
    home.mkdir(parents=True, exist_ok=True)
    agents.mkdir(parents=True, exist_ok=True)
    plist = agents / f"{LABEL}.plist"
    log = str(home / "tapnest.log")
    plist.write_bytes(plistlib.dumps({
        "Label": LABEL,
        "ProgramArguments": _arguments(python, port),
        "RunAtLoad": True,  # KeepAlive yok: port doluysa sonsuz yeniden deneme olmasın
        "StandardOutPath": log,
        "StandardErrorPath": log,
    }))
    run(["/bin/launchctl", "bootout", f"gui/{uid}/{LABEL}"])
    for _ in range(10):  # bootout eşzamansızdır; bootstrap hemen sonra başarısız olabilir
        if run(["/bin/launchctl", "bootstrap", f"gui/{uid}", str(plist)]) == 0:
            return
        wait(0.5)
    raise RuntimeError("Otomatik başlatılamadı (launchctl)")


def enabled_mac(agents: Path) -> bool:
    return (agents / f"{LABEL}.plist").exists()


def disable_mac(agents: Path, run: Callable[[list[str]], int] = _run,
                uid: int | None = None) -> None:
    uid = os.getuid() if uid is None else uid
    run(["/bin/launchctl", "bootout", f"gui/{uid}/{LABEL}"])
    (agents / f"{LABEL}.plist").unlink(missing_ok=True)


class _Registry:
    """HKCU Run anahtarı; yalnız Windows'ta kullanılır."""

    def set(self, name: str, value: str) -> None:
        import winreg
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
            winreg.SetValueEx(key, name, 0, winreg.REG_SZ, value)

    def delete(self, name: str) -> None:
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0,
                                winreg.KEY_SET_VALUE) as key:
                winreg.DeleteValue(key, name)
        except FileNotFoundError:
            pass


def _spawn(args: list[str]) -> None:
    subprocess.Popen(args, creationflags=getattr(subprocess, "DETACHED_PROCESS", 0),
                     close_fds=True)


def enable_windows(port: int, python: str, registry=None,
                   spawn: Callable[[list[str]], None] = _spawn) -> None:
    windowless = Path(python).with_name("pythonw.exe")  # konsol penceresi açmaz
    args = _arguments(str(windowless if windowless.exists() else python), port)
    (_Registry() if registry is None else registry).set("TapNest", f'"{args[0]}" ' + " ".join(args[1:]))
    spawn(args)


def disable_windows(registry=None) -> None:
    (_Registry() if registry is None else registry).delete("TapNest")


def enable(port: int) -> None:
    if sys.platform == "darwin":
        enable_mac(port, sys.executable, default_home(), _agents())
    elif sys.platform == "win32":
        enable_windows(port, sys.executable)
    else:
        raise RuntimeError("Otomatik başlatma yalnız macOS ve Windows'ta desteklenir")


def enabled() -> bool:
    return sys.platform == "darwin" and enabled_mac(_agents())


def disable() -> None:
    if sys.platform == "darwin":
        disable_mac(_agents())
    elif sys.platform == "win32":
        disable_windows()
