"""Windows backend'i. Gerçek bir Windows bilgisayarda henüz denenmedi."""
from __future__ import annotations

import ctypes
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Callable

from tapnest.backends.base import ActionError, AudioState, Backend


def _start_menu_dirs() -> list[Path]:
    return [Path(os.environ[name]) / "Microsoft" / "Windows" / "Start Menu" / "Programs"
            for name in ("APPDATA", "PROGRAMDATA") if name in os.environ]


def _startfile(target: str) -> None:
    os.startfile(target)  # yalnızca Windows'ta vardır


def _com_init() -> None:
    import comtypes
    comtypes.CoInitialize()


def _endpoint(microphone: bool):
    from comtypes import CLSCTX_ALL
    from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume

    device = AudioUtilities.GetMicrophone() if microphone else AudioUtilities.GetSpeakers()
    if device is None:
        raise ActionError("Ses aygıtı bulunamadı")
    if hasattr(device, "EndpointVolume"):
        return device.EndpointVolume
    interface = device.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
    return interface.QueryInterface(IAudioEndpointVolume)


class WindowsBackend(Backend):
    platform = "windows"

    def __init__(self, app_dirs: list[Path] | None = None,
                 start: Callable[[str], None] = _startfile,
                 endpoint: Callable[[bool], object] = _endpoint,
                 com_init: Callable[[], None] = _com_init):
        self.app_dirs = _start_menu_dirs() if app_dirs is None else app_dirs
        self.start = start
        self.endpoint = endpoint
        # COM nesneleri tek, kalıcı bir iş parçacığında yaşar ve COM kapatılmaz:
        # kapatıldıktan sonra bırakılan işaretçi süreci çökertebilir.
        self._com = ThreadPoolExecutor(max_workers=1, initializer=com_init)

    def list_apps(self) -> list[dict]:
        apps = {path.stem: str(path)
                for folder in self.app_dirs if folder.is_dir()
                for path in folder.rglob("*.lnk")}
        return [{"name": name, "path": apps[name]} for name in sorted(apps, key=str.casefold)]

    def open_app(self, target: str) -> None:
        if not Path(target).exists():
            raise ActionError("Uygulama bulunamadı")
        try:
            self.start(target)
        except OSError as error:
            raise ActionError("Uygulama açılamadı") from error

    def unsupported_keys(self) -> list[str]:
        from tapnest.backends.keys import unsupported
        scan = ctypes.windll.user32.VkKeyScanW
        scan.restype = ctypes.c_short
        # Üst bayt: Shift/AltGr gerekir (-1: tuş yok). İkisi de kısayol olamaz.
        return unsupported(lambda char: scan(ord(char)) >> 8 == 0)

    def _audio(self, microphone: bool, action: Callable):
        def run():
            try:
                return action(self.endpoint(microphone))
            except ActionError:
                raise
            except Exception as error:
                raise ActionError("Ses ayarı yapılamadı") from error

        return self._com.submit(run).result()

    def _read(self, microphone: bool, action: Callable):
        try:
            return self._audio(microphone, action)
        except ActionError:
            return None

    def audio_state(self) -> AudioState:
        speaker = self._read(False, lambda e: (
            round(e.GetMasterVolumeLevelScalar() * 100), bool(e.GetMute())))
        volume, muted = speaker or (None, None)
        return AudioState(volume, muted, self._read(True, lambda e: bool(e.GetMute())))

    def set_volume(self, value: int) -> None:
        level = max(0, min(100, int(value))) / 100
        self._audio(False, lambda e: e.SetMasterVolumeLevelScalar(level, None))

    def set_muted(self, muted: bool) -> None:
        self._audio(False, lambda e: e.SetMute(int(muted), None))

    def set_mic_muted(self, muted: bool) -> None:
        self._audio(True, lambda e: e.SetMute(int(muted), None))
