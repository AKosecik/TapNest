"""Ayar sayfası: yalnızca bu bilgisayardan erişilir."""
from __future__ import annotations

import asyncio
import io
import ipaddress
import socket
import subprocess
import sys

import qrcode
import qrcode.image.svg
from aiohttp import web

from tapnest.config import KEYS, ConfigError, layout_to_dict, parse_layout
from tapnest.server import AUTH, HUB, WEB

PREFIXES = ("/editor", "/static/editor")


def is_local(request: web.BaseRequest) -> bool:
    try:
        return ipaddress.ip_address(request.remote or "").is_loopback
    except ValueError:
        return False


def _port(request: web.Request) -> int:
    return request.transport.get_extra_info("sockname")[1]


@web.middleware
async def guard(request: web.Request, handler):
    if request.path.startswith(PREFIXES):
        port = _port(request)
        # Host denetimi DNS rebinding'e, Origin denetimi başka sitelerden gelen isteğe karşı.
        allowed = {f"localhost:{port}", f"127.0.0.1:{port}"}
        origin = request.headers.get("Origin")
        if (not is_local(request) or request.host not in allowed
                or (origin is not None and origin != f"http://{request.host}")):
            raise web.HTTPForbidden(text="Ayar sayfası yalnızca bu bilgisayardan açılır")
    return await handler(request)


def _local_name() -> str:
    """mDNS (.local) adı. Mac'te gethostname() router'ın verdiği ad olabilir."""
    if sys.platform == "darwin":
        try:
            name = subprocess.check_output(
                ["/usr/sbin/scutil", "--get", "LocalHostName"], text=True, timeout=2).strip()
            if name:
                return name
        except (OSError, subprocess.SubprocessError):
            pass
    return socket.gethostname().split(".")[0]


def lan_addresses(port: int) -> list[str]:
    name = _local_name()
    hosts = [f"{name}.local"] if name else []
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
        try:
            probe.connect(("10.255.255.255", 1))  # paket gönderilmez
            address = probe.getsockname()[0]
            if not address.startswith("127."):
                hosts.append(address)
        except OSError:
            pass
    if sys.platform == "win32":
        hosts.reverse()  # Windows'ta .local adı her zaman çözülmez
    return [f"http://{host}:{port}" for host in hosts or ["localhost"]]


async def _page(request: web.Request) -> web.FileResponse:
    return web.FileResponse(WEB / "editor" / "index.html")


async def _state(request: web.Request) -> web.Response:
    hub, auth = request.app[HUB], request.app[AUTH]
    return web.json_response({
        "layout": layout_to_dict(hub.store.layout),
        "apps": await asyncio.to_thread(hub.backend.list_apps),
        "devices": auth.devices(),
        "urls": lan_addresses(_port(request)),
        "warnings": hub.backend.warnings(),
        "platform": hub.backend.platform,
        # unsupported_keys ana iş parçacığında kalmalı (macOS klavye API'si).
        "keys": [k for k in KEYS if k not in hub.backend.unsupported_keys()],
    })


async def _save_layout(request: web.Request) -> web.Response:
    hub = request.app[HUB]
    try:
        layout = parse_layout(await request.json())
    except ConfigError as error:
        return web.json_response({"error": str(error)}, status=400)
    except ValueError:
        return web.json_response({"error": "Geçersiz istek"}, status=400)
    hub.store.layout = layout
    hub.store.save()
    await hub.broadcast_layout()
    return web.json_response({"ok": True})


async def _code(request: web.Request) -> web.Response:
    return web.json_response({"code": request.app[AUTH].new_code()})


async def _delete_device(request: web.Request) -> web.Response:
    device_id = request.match_info["id"]
    if not request.app[AUTH].revoke(device_id):
        raise web.HTTPNotFound()
    await request.app[HUB].kick(device_id)
    return web.json_response({"ok": True})


async def _qr(request: web.Request) -> web.Response:
    urls = lan_addresses(_port(request))
    index = request.query.get("i", "0")
    if not index.isdigit() or int(index) >= len(urls):
        raise web.HTTPNotFound()
    buffer = io.BytesIO()
    qrcode.make(urls[int(index)], image_factory=qrcode.image.svg.SvgPathImage).save(buffer)
    return web.Response(body=buffer.getvalue(), content_type="image/svg+xml")


def setup_editor(app: web.Application) -> None:
    app.middlewares.append(guard)
    app.router.add_get("/editor", _page)
    app.router.add_get("/editor/api/state", _state)
    app.router.add_put("/editor/api/layout", _save_layout)
    app.router.add_post("/editor/api/code", _code)
    app.router.add_delete("/editor/api/devices/{id}", _delete_device)
    app.router.add_get("/editor/api/qr.svg", _qr)
    app.router.add_static("/static/editor", WEB / "editor")
