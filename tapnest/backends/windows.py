"""Windows backend'i. Gerçek bir Windows bilgisayarda henüz denenmedi."""
from __future__ import annotations

import os
from contextlib import contextmanager
from pathlib import Path
from typing import Callable

from tapnest.backends.base import ActionError, AudioState, Backend


def _start_menu_dirs() -> list[Path]:
    return [Path(os.environ[name]) / "Microsoft" / "Windows" / "Start Menu" / "Programs"
            for name in ("APPDATA", "PROGRAMDATA") if name in os.environ]


def _startfile(target: str) -> None:
    os.startfile(target)  # yalnızca Windows'ta vardır


class WindowsBackend(Backend):
    platform = "windows"

    def __init__(self, app_dirs: list[Path] | None = None,
                 start: Callable[[str], None] = _startfile):
        self.app_dirs = _start_menu_dirs() if app_dirs is None else app_dirs
        self.start = start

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

    @contextmanager
    def _endpoint(self, microphone: bool):
        """Ses uç noktası. Çağıran iş parçacığında COM'u hazırlar."""
        import comtypes
        from comtypes import CLSCTX_ALL
        from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume

        comtypes.CoInitialize()
        try:
            device = (AudioUtilities.GetMicrophone() if microphone
                      else AudioUtilities.GetSpeakers())
            if device is None:
                raise ActionError("Ses aygıtı bulunamadı")
            if hasattr(device, "EndpointVolume"):
                yield device.EndpointVolume
            else:
                interface = device.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
                yield interface.QueryInterface(IAudioEndpointVolume)
        except ActionError:
            raise
        except Exception as error:
            raise ActionError("Ses ayarı yapılamadı") from error
        finally:
            comtypes.CoUninitialize()

    def audio_state(self) -> AudioState:
        volume = muted = mic = None
        try:
            with self._endpoint(False) as speaker:
                volume = round(speaker.GetMasterVolumeLevelScalar() * 100)
                muted = bool(speaker.GetMute())
        except ActionError:
            pass
        try:
            with self._endpoint(True) as microphone:
                mic = bool(microphone.GetMute())
        except ActionError:
            pass
        return AudioState(volume, muted, mic)

    def set_volume(self, value: int) -> None:
        with self._endpoint(False) as speaker:
            speaker.SetMasterVolumeLevelScalar(max(0, min(100, int(value))) / 100, None)

    def set_muted(self, muted: bool) -> None:
        with self._endpoint(False) as speaker:
            speaker.SetMute(int(muted), None)

    def set_mic_muted(self, muted: bool) -> None:
        with self._endpoint(True) as microphone:
            microphone.SetMute(int(muted), None)
