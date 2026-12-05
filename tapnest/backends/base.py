"""İşletim sistemine özel işlerin ortak arayüzü."""
from __future__ import annotations

from dataclasses import dataclass


class ActionError(Exception):
    """Mesajı kullanıcıya gösterilir."""


@dataclass
class AudioState:
    volume: int | None
    muted: bool | None
    mic_muted: bool | None


class Backend:
    platform = ""

    def list_apps(self) -> list[dict]:
        raise NotImplementedError

    def open_app(self, target: str) -> None:
        raise NotImplementedError

    def send_shortcut(self, modifiers: list[str], key: str) -> None:
        from tapnest.backends import keys
        keys.send(modifiers, key)

    def audio_state(self) -> AudioState:
        raise NotImplementedError

    def set_volume(self, value: int) -> None:
        raise NotImplementedError

    def set_muted(self, muted: bool) -> None:
        raise NotImplementedError

    def set_mic_muted(self, muted: bool) -> None:
        raise NotImplementedError

    def warnings(self) -> list[str]:
        return []
