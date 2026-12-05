from __future__ import annotations

import ctypes
import subprocess
from pathlib import Path
from typing import Callable

from tapnest.backends.base import ActionError, AudioState, Backend

OSASCRIPT = "/usr/bin/osascript"
DEFAULT_MIC_LEVEL = 75
PERMISSION_MESSAGE = (
    "Kısayollar için: Sistem Ayarları > Gizlilik ve Güvenlik > "
    "Erişilebilirlik'ten Python'a (Terminal'den başlattıysanız Terminal'e) izin verip "
    "TapNest'i yeniden başlatın."
)
APP_DIRS = [
    Path("/Applications"),
    Path("/Applications/Utilities"),
    Path("/System/Applications"),
    Path("/System/Applications/Utilities"),
    Path.home() / "Applications",
]


def _run(args: list[str]) -> str:
    return subprocess.run(args, capture_output=True, text=True, check=True, timeout=10).stdout


def _trusted() -> bool:
    services = ctypes.CDLL(
        "/System/Library/Frameworks/ApplicationServices.framework/ApplicationServices")
    services.AXIsProcessTrusted.restype = ctypes.c_bool
    return services.AXIsProcessTrusted()


class MacBackend(Backend):
    platform = "mac"

    def __init__(self, store, run: Callable[[list[str]], str] = _run,
                 app_dirs: list[Path] | None = None,
                 trusted: Callable[[], bool] = _trusted):
        self.store = store
        self.run = run
        self.app_dirs = APP_DIRS if app_dirs is None else app_dirs
        self.trusted = trusted

    def list_apps(self) -> list[dict]:
        apps = [{"name": path.stem, "path": str(path)}
                for folder in self.app_dirs if folder.is_dir()
                for path in folder.glob("*.app")]
        return sorted(apps, key=lambda a: a["name"].casefold())

    def open_app(self, target: str) -> None:
        if not Path(target).exists():
            raise ActionError("Uygulama bulunamadı")
        try:
            self.run(["/usr/bin/open", target])
        except (OSError, subprocess.SubprocessError) as error:
            raise ActionError("Uygulama açılamadı") from error

    def send_shortcut(self, modifiers: list[str], key: str) -> None:
        if not self.trusted():
            raise ActionError(PERMISSION_MESSAGE)
        super().send_shortcut(modifiers, key)

    def unsupported_keys(self) -> list[str]:
        # pynput bulamadığı karakteri 0 koduyla (fiziksel A tuşu) gönderir.
        from pynput._util.darwin import get_unicode_to_keycode_map

        from tapnest.backends.keys import unsupported
        layout = get_unicode_to_keycode_map()
        return unsupported(lambda char: char in layout)

    def warnings(self) -> list[str]:
        return [] if self.trusted() else [PERMISSION_MESSAGE]

    def _script(self, script: str) -> str:
        try:
            return self.run([OSASCRIPT, "-e", script])
        except (OSError, subprocess.SubprocessError) as error:
            raise ActionError("Ses ayarı yapılamadı") from error

    def _settings(self) -> dict[str, str]:
        output = self._script("get volume settings")
        return dict(part.strip().split(":", 1) for part in output.split(",") if ":" in part)

    @staticmethod
    def _number(value: str | None) -> int | None:
        return int(value) if value and value.isdigit() else None

    def audio_state(self) -> AudioState:
        settings = self._settings()
        mic = self._number(settings.get("input volume"))
        return AudioState(
            volume=self._number(settings.get("output volume")),
            muted={"true": True, "false": False}.get(settings.get("output muted")),
            mic_muted=None if mic is None else mic == 0,
        )

    def set_volume(self, value: int) -> None:
        self._script(f"set volume output volume {max(0, min(100, int(value)))}")

    def set_muted(self, muted: bool) -> None:
        self._script(f"set volume {'with' if muted else 'without'} output muted")

    def set_mic_muted(self, muted: bool) -> None:
        level = self._number(self._settings().get("input volume"))
        if level is None:
            raise ActionError("Bu mikrofon desteklenmiyor")
        if muted:
            if level > 0:
                self.store.mic_level = level
                self.store.save()
            self._script("set volume input volume 0")
        elif level == 0:
            restore = self.store.mic_level or DEFAULT_MIC_LEVEL
            self._script(f"set volume input volume {restore}")
