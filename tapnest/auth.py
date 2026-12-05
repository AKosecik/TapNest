"""Eşleştirme kodu ve cihaz anahtarları."""
from __future__ import annotations

import hashlib
import hmac
import secrets
import time
from typing import Callable

from tapnest.config import ConfigStore

CODE_TTL = 120
MAX_ATTEMPTS = 5


def _digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


class Auth:
    def __init__(self, store: ConfigStore, clock: Callable[[], float] = time.monotonic):
        self.store = store
        self.clock = clock
        self._code: str | None = None
        self._expires = 0.0
        self._attempts = 0

    def new_code(self) -> str:
        self._code = f"{secrets.randbelow(10**6):06d}"
        self._expires = self.clock() + CODE_TTL
        self._attempts = 0
        return self._code

    def pair(self, code: str, name: str) -> str | None:
        if self._code is None or self.clock() > self._expires:
            return None
        if not hmac.compare_digest(code.encode(), self._code.encode()):
            self._attempts += 1
            if self._attempts >= MAX_ATTEMPTS:
                self._code = None
            return None
        self._code = None
        token = secrets.token_urlsafe(32)
        self.store.devices.append({
            "id": secrets.token_hex(8),
            "name": name.strip()[:40] or "Cihaz",
            "hash": _digest(token),
        })
        self.store.save()
        return token

    def verify(self, token: str) -> str | None:
        digest = _digest(token)
        for device in self.store.devices:
            if hmac.compare_digest(device["hash"], digest):
                return device["id"]
        return None

    def devices(self) -> list[dict]:
        return [{"id": d["id"], "name": d["name"]} for d in self.store.devices]

    def revoke(self, device_id: str) -> bool:
        remaining = [d for d in self.store.devices if d["id"] != device_id]
        if len(remaining) == len(self.store.devices):
            return False
        self.store.devices = remaining
        self.store.save()
        return True
