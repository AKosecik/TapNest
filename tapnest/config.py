"""Ayar modeli, doğrulama ve JSON dosyasına kayıt."""
from __future__ import annotations

import json
import logging
import os
import string
import sys
import threading
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Literal

log = logging.getLogger(__name__)

MAX_BUTTONS = 15
MAX_APPS = 10
MODIFIERS = ("ctrl", "alt", "shift", "cmd")
KEYS = (
    *string.ascii_lowercase,
    *string.digits,
    *(f"f{n}" for n in range(1, 13)),
    "enter", "tab", "space", "esc", "backspace", "delete",
    "up", "down", "left", "right", "home", "end", "page_up", "page_down",
    "-", "=", "[", "]", ";", "'", ",", ".", "/", "\\",
)


class ConfigError(ValueError):
    """Geçersiz ayar. Mesajı kullanıcıya gösterilir."""


@dataclass
class Button:
    id: str
    label: str
    emoji: str
    type: Literal["app", "shortcut"]
    targets: list[str] = field(default_factory=list)
    modifiers: list[str] = field(default_factory=list)
    key: str | None = None


@dataclass
class Page:
    id: str
    buttons: list[Button]


@dataclass
class Layout:
    pages: list[Page]


def _text(data: dict, name: str, limit: int, required: bool = True) -> str:
    value = data.get(name, "")
    if not isinstance(value, str) or len(value) > limit or (required and not value.strip()):
        raise ConfigError(f"Geçersiz alan: {name}")
    return value


def _parse_targets(data: dict) -> list[str]:
    targets = data.get("targets")
    if targets is None and "target" in data:  # eski ayar dosyaları tek hedef tutardı
        targets = [data["target"]]
    if not isinstance(targets, list) or not 1 <= len(targets) <= MAX_APPS:
        raise ConfigError(f"Bir tuşa 1 ile {MAX_APPS} arası uygulama seçin")
    for target in targets:
        if not isinstance(target, str) or not target.strip() or len(target) > 1024:
            raise ConfigError("Geçersiz alan: targets")
    if len(set(targets)) != len(targets):
        raise ConfigError("Aynı uygulama iki kez eklenemez")
    return targets


def _parse_button(data: object) -> Button:
    if not isinstance(data, dict):
        raise ConfigError("Geçersiz tuş")
    button = Button(
        id=_text(data, "id", 64),
        label=_text(data, "label", 40, required=False),
        emoji=_text(data, "emoji", 16, required=False),
        type=data.get("type"),
    )
    if button.type == "app":
        button.targets = _parse_targets(data)
    elif button.type == "shortcut":
        modifiers = data.get("modifiers", [])
        if not isinstance(modifiers, list) or any(m not in MODIFIERS for m in modifiers):
            raise ConfigError("Geçersiz değiştirici tuş")
        button.modifiers = [m for m in MODIFIERS if m in modifiers]
        button.key = data.get("key")
        if button.key not in KEYS:
            raise ConfigError("Kısayol için bir ana tuş seçin")
    else:
        raise ConfigError("Tuş türü seçin")
    return button


def parse_layout(data: object) -> Layout:
    if not isinstance(data, dict) or not isinstance(data.get("pages"), list) or not data["pages"]:
        raise ConfigError("En az bir sayfa olmalı")
    pages, seen = [], set()
    for raw in data["pages"]:
        if not isinstance(raw, dict) or not isinstance(raw.get("buttons"), list):
            raise ConfigError("Geçersiz sayfa")
        if len(raw["buttons"]) > MAX_BUTTONS:
            raise ConfigError(f"Bir sayfada en fazla {MAX_BUTTONS} tuş olabilir")
        page = Page(_text(raw, "id", 64), [_parse_button(b) for b in raw["buttons"]])
        for item in (page, *page.buttons):
            key = (type(item), item.id)
            if key in seen:
                raise ConfigError("Yinelenen kimlik")
            seen.add(key)
        pages.append(page)
    return Layout(pages)


def layout_to_dict(layout: Layout) -> dict:
    return asdict(layout)


def default_home() -> Path:
    if os.environ.get("TAPNEST_HOME"):
        return Path(os.environ["TAPNEST_HOME"])
    if sys.platform == "win32":
        return Path(os.environ.get("APPDATA", Path.home())) / "TapNest"
    return Path.home() / "Library" / "Application Support" / "TapNest"


class ConfigStore:
    def __init__(self, home: Path | None = None):
        self.home = Path(home) if home else default_home()
        self.path = self.home / "config.json"
        self._lock = threading.Lock()
        self._reset()
        if self.path.exists():
            try:
                self._load()
            except (ValueError, TypeError, KeyError, AttributeError) as error:
                log.warning("Ayar dosyası bozuk, kenara alındı: %s", error)
                os.replace(self.path, self.home / "config.json.bozuk")
                self._reset()

    def _reset(self) -> None:
        self.layout = Layout([Page("sayfa-1", [])])
        self.devices: list[dict] = []
        self.mic_level: int | None = None

    def _load(self) -> None:
        data = json.loads(self.path.read_text(encoding="utf-8"))
        self.layout = parse_layout(data["layout"])
        self.devices = [
            {"id": str(d["id"]), "name": str(d["name"]), "hash": str(d["hash"])}
            for d in data.get("devices", [])
        ]
        level = data.get("mic_level")
        self.mic_level = level if isinstance(level, int) else None

    def save(self) -> None:
        with self._lock:
            self.home.mkdir(parents=True, exist_ok=True)
            data = {
                "layout": layout_to_dict(self.layout),
                "devices": self.devices,
                "mic_level": self.mic_level,
            }
            temp = self.path.with_suffix(".tmp")
            temp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
            os.replace(temp, self.path)

    def find_button(self, button_id: str) -> Button | None:
        for page in self.layout.pages:
            for button in page.buttons:
                if button.id == button_id:
                    return button
        return None
