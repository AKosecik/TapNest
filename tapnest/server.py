"""Panel sayfası, eşleştirme ve WebSocket sunucusu."""
from __future__ import annotations

import asyncio
import json
import logging
import math
import re
from contextlib import suppress
from dataclasses import asdict
from pathlib import Path

from aiohttp import WSMsgType, web

from tapnest.auth import Auth
from tapnest.backends.base import ActionError, AudioState, Backend
from tapnest.config import ConfigStore

log = logging.getLogger(__name__)

WEB = Path(__file__).parent / "web"
AUTH_TIMEOUT = 10


def _app_name(target: str) -> str:
    name = re.split(r"[\\/]", target.rstrip("\\/"))[-1]
    return name.rsplit(".", 1)[0] if "." in name else name


class Hub:
    """Bağlı cihazlar ve komutların çalıştırılması."""

    def __init__(self, store: ConfigStore, backend: Backend):
        self.store = store
        self.backend = backend
        self.clients: dict[web.WebSocketResponse, str] = {}
        self._audio = asyncio.Lock()
        self._state: dict | None = None
        self._volume: tuple | None = None  # (değer, isteyen cihaz, req)
        self._volume_task: asyncio.Task | None = None

    def layout(self) -> dict:
        """Cihaza giden görünüm: tuşların hedefleri bilerek yoktur."""
        return {"pages": [
            {"id": page.id, "buttons": [
                {"id": b.id, "label": b.label, "emoji": b.emoji} for b in page.buttons]}
            for page in self.store.layout.pages]}

    async def read_state(self) -> dict:
        async with self._audio:
            try:
                state = await asyncio.to_thread(self.backend.audio_state)
            except Exception as error:
                log.debug("Ses durumu okunamadı: %s", error)
                state = AudioState(None, None, None)
        return asdict(state)

    async def send(self, ws: web.WebSocketResponse, message: dict) -> None:
        with suppress(ConnectionError, RuntimeError):
            await ws.send_json(message)

    async def broadcast(self, message: dict) -> None:
        await asyncio.gather(*(self.send(ws, message) for ws in list(self.clients)))

    async def broadcast_layout(self) -> None:
        await self.broadcast({"type": "layout", "layout": self.layout()})

    async def broadcast_state(self, force: bool = False) -> None:
        state = await self.read_state()
        if force or state != self._state:
            self._state = state
            await self.broadcast({"type": "state", "state": state})

    async def kick(self, device_id: str) -> None:
        for ws, owner in list(self.clients.items()):
            if owner == device_id:
                self.clients.pop(ws, None)
                await self.send(ws, {"type": "unauthorized"})
                await ws.close()

    async def handle(self, ws: web.WebSocketResponse, message: dict) -> None:
        kind, value = message.get("type"), message.get("value")
        button_id = message.get("id") if kind == "press" else None
        try:
            if kind == "press":
                await self._press(button_id)
            elif (kind == "volume" and type(value) in (int, float)
                    and math.isfinite(value)):
                self._queue_volume(ws, max(0, min(100, round(value))), message.get("req"))
                return
            elif kind in ("mute", "mic") and type(value) is bool:
                action = self.backend.set_muted if kind == "mute" else self.backend.set_mic_muted
                await self._set_audio(action, value)
            else:
                return
            error = None
        except ActionError as problem:
            error = str(problem)
        except Exception:
            log.exception("Komut çalıştırılamadı")
            error = "Beklenmeyen hata"
        if kind == "press" or error:
            await self.send(ws, {"type": "result", "req": message.get("req"),
                                 "id": button_id, "ok": error is None, "error": error})
        if kind != "press":
            await self.broadcast_state(force=True)

    async def _press(self, button_id: object) -> None:
        button = self.store.find_button(button_id) if isinstance(button_id, str) else None
        if button is None:
            raise ActionError("Tuş bulunamadı")
        if button.type == "app":
            await self._open_apps(button.targets)
        else:
            # pynput macOS'ta yan iş parçacığında çökebilir: ana döngüde çağrılır.
            self.backend.send_shortcut(button.modifiers, button.key)

    async def _open_apps(self, targets: list[str]) -> None:
        """Hepsini aynı anda açar; biri başarısız olsa da diğerleri açılır."""
        results = await asyncio.gather(
            *(asyncio.to_thread(self.backend.open_app, t) for t in targets),
            return_exceptions=True)
        problems = []
        for target, result in zip(targets, results):
            if not isinstance(result, BaseException):
                continue
            if isinstance(result, ActionError):
                reason = str(result)
            else:
                log.error("Uygulama açılamadı: %s", target, exc_info=result)
                reason = "Beklenmeyen hata"
            problems.append(f"{_app_name(target)}: {reason}" if len(targets) > 1 else reason)
        if problems:
            raise ActionError("; ".join(problems))

    async def _set_audio(self, action, value) -> None:
        async with self._audio:
            await asyncio.to_thread(action, value)

    # Sürgü saniyede ~10 değer yollar, işletim sistemi daha yavaştır: yalnız en son
    # değer uygulanır ve mesaj döngüsü (tuş basışları) beklemez.
    def _queue_volume(self, ws: web.WebSocketResponse, value: int, req: object) -> None:
        self._volume = (value, ws, req)
        if self._volume_task is None or self._volume_task.done():
            self._volume_task = asyncio.create_task(self._apply_volume())

    async def _apply_volume(self) -> None:
        while self._volume is not None:
            while self._volume is not None:
                value, ws, req = self._volume
                self._volume = None
                try:
                    await self._set_audio(self.backend.set_volume, value)
                except Exception as problem:
                    if not isinstance(problem, ActionError):
                        log.exception("Ses ayarlanamadı")
                        problem = ActionError("Beklenmeyen hata")
                    await self.send(ws, {"type": "result", "req": req, "id": None,
                                         "ok": False, "error": str(problem)})
            await self.broadcast_state(force=True)

    async def poll(self, interval: float) -> None:
        while True:
            await asyncio.sleep(interval)
            # Ses uygulanırken ara değerleri yayınlama: sürgü geri zıplar.
            busy = self._volume_task is not None and not self._volume_task.done()
            if self.clients and not busy:
                await self.broadcast_state()


HUB = web.AppKey("hub", Hub)
AUTH = web.AppKey("auth", Auth)


def _parse(text: str) -> dict:
    try:
        data = json.loads(text)
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


async def _index(request: web.Request) -> web.FileResponse:
    return web.FileResponse(WEB / "panel" / "index.html")


async def _pair(request: web.Request) -> web.Response:
    data = _parse(await request.text())
    code, name = data.get("code"), data.get("name", "")
    if not isinstance(code, str) or not isinstance(name, str):
        return web.json_response({"error": "Geçersiz istek"}, status=400)
    token = request.app[AUTH].pair(code.strip(), name)
    if token is None:
        return web.json_response({"error": "Kod geçersiz veya süresi dolmuş"}, status=403)
    return web.json_response({"token": token})


async def _websocket(request: web.Request) -> web.WebSocketResponse:
    hub, auth = request.app[HUB], request.app[AUTH]
    ws = web.WebSocketResponse(heartbeat=20, max_msg_size=4096)
    await ws.prepare(request)
    try:
        first = await ws.receive(timeout=AUTH_TIMEOUT)
    except asyncio.TimeoutError:
        await ws.close()
        return ws
    data = _parse(first.data) if first.type == WSMsgType.TEXT else {}
    token = data.get("token")
    device_id = (auth.verify(token)
                 if data.get("type") == "auth" and isinstance(token, str) else None)
    if device_id is None:
        await hub.send(ws, {"type": "unauthorized"})
        await ws.close()
        return ws
    state = await hub.read_state()
    await hub.send(ws, {"type": "hello", "layout": hub.layout(), "state": state})
    hub.clients[ws] = device_id
    try:
        async for message in ws:
            if ws not in hub.clients:
                break
            if message.type == WSMsgType.TEXT:
                await hub.handle(ws, _parse(message.data))
    finally:
        hub.clients.pop(ws, None)
    return ws


async def _no_cache(request: web.Request, response: web.StreamResponse) -> None:
    response.headers.setdefault("Cache-Control", "no-cache")


async def _background(app: web.Application, interval: float):
    task = asyncio.create_task(app[HUB].poll(interval))
    yield
    task.cancel()
    with suppress(asyncio.CancelledError):
        await task


async def _close_sockets(app: web.Application) -> None:
    for ws in list(app[HUB].clients):
        await ws.close()


def create_app(store: ConfigStore, auth: Auth, backend: Backend,
               poll_interval: float = 1.0) -> web.Application:
    app = web.Application()
    app[HUB] = Hub(store, backend)
    app[AUTH] = auth
    app.router.add_get("/", _index)
    app.router.add_post("/api/pair", _pair)
    app.router.add_get("/ws", _websocket)
    app.router.add_static("/static/panel", WEB / "panel")
    from tapnest.editor import setup_editor  # döngüsel içe aktarmayı önler
    setup_editor(app)
    app.on_response_prepare.append(_no_cache)
    app.cleanup_ctx.append(lambda a: _background(a, poll_interval))
    app.on_shutdown.append(_close_sockets)
    return app
