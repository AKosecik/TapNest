import sys

from tapnest.backends.base import ActionError, AudioState, Backend

__all__ = ["ActionError", "AudioState", "Backend", "get_backend"]


def get_backend(store) -> Backend:
    if sys.platform == "darwin":
        from tapnest.backends.macos import MacBackend
        return MacBackend(store)
    if sys.platform == "win32":
        from tapnest.backends.windows import WindowsBackend
        return WindowsBackend()
    raise RuntimeError("TapNest yalnızca macOS ve Windows'ta çalışır")
