"""pynput ile klavye kısayolu gönderme."""
from __future__ import annotations

from tapnest.backends.base import ActionError

_controller = None


def send(modifiers: list[str], key: str, controller=None) -> None:
    global _controller
    from pynput.keyboard import Controller, Key

    if controller is None:
        _controller = _controller or Controller()
        controller = _controller
    main = key if len(key) == 1 else getattr(Key, key)
    pressed = []
    try:
        for item in [*(getattr(Key, m) for m in modifiers), main]:
            controller.press(item)
            pressed.append(item)
    except Exception as error:
        raise ActionError("Kısayol gönderilemedi") from error
    finally:
        for item in reversed(pressed):
            controller.release(item)
