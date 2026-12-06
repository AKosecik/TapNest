import pytest
from aiohttp.test_utils import make_mocked_request

from tapnest.config import ConfigStore
from tapnest.editor import is_local
from conftest import LAYOUT, next_of

PATHS = ["/editor", "/static/editor/editor.js", "/editor/api/state", "/editor/api/qr.svg"]


class Transport:
    def __init__(self, peer):
        self.peer = peer

    def get_extra_info(self, name, default=None):
        return (self.peer, 5000) if name == "peername" else default


@pytest.mark.parametrize("peer,expected", [
    ("127.0.0.1", True), ("::1", True), ("192.168.1.20", False), ("10.0.0.5", False)])
def test_remote_address(peer, expected):
    request = make_mocked_request("GET", "/editor", transport=Transport(peer))
    assert is_local(request) is expected


@pytest.mark.parametrize("path", PATHS)
async def test_remote_forbidden(client, monkeypatch, path):
    monkeypatch.setattr("tapnest.editor.is_local", lambda request: False)
    assert (await client.get(path)).status == 403


@pytest.mark.parametrize("path", PATHS)
async def test_foreign_host_forbidden(client, path):
    response = await client.get(path, headers={"Host": "evil.example"})
    assert response.status == 403


async def test_foreign_origin_forbidden(client, store):
    headers = {"Origin": "http://evil.example"}
    response = await client.put("/editor/api/layout", json=LAYOUT, headers=headers)
    assert response.status == 403
    assert (await client.post("/editor/api/code", headers=headers)).status == 403


async def test_own_origin_allowed(client):
    origin = {"Origin": f"http://{client.host}:{client.port}"}
    assert (await client.post("/editor/api/code", headers=origin)).status == 200


async def test_state(client, auth, token):
    data = await (await client.get("/editor/api/state")).json()
    assert data["layout"]["pages"][0]["buttons"][0]["targets"] == ["/Applications/Safari.app"]
    assert data["apps"][0]["name"] == "Safari" and data["platform"] == "mac"
    assert data["devices"][0]["name"] == "iPad" and "hash" not in data["devices"][0]
    assert data["urls"] and "c" in data["keys"] and data["warnings"] == []


async def test_qr(client):
    response = await client.get("/editor/api/qr.svg?i=0")
    assert response.content_type == "image/svg+xml" and "<svg" in await response.text()
    assert (await client.get("/editor/api/qr.svg?i=99")).status == 404
    assert (await client.get("/editor/api/qr.svg?i=-1")).status == 404


async def test_save_layout_updates_panels(client, connect, store):
    ws, _ = await connect()
    new = {"pages": [{"id": "p1", "buttons": []}, {"id": "p2", "buttons": []}]}
    assert (await client.put("/editor/api/layout", json=new)).status == 200
    assert len((await next_of(ws, "layout"))["layout"]["pages"]) == 2
    assert len(ConfigStore(store.home).layout.pages) == 2


async def test_invalid_layout_keeps_old(client, store):
    response = await client.put("/editor/api/layout", json={"pages": []})
    assert response.status == 400 and (await response.json())["error"]
    assert (await client.put("/editor/api/layout", data="bozuk")).status == 400
    assert len(store.layout.pages[0].buttons) == 2


async def test_code_pairs_a_device(client, auth):
    code = (await (await client.post("/editor/api/code")).json())["code"]
    response = await client.post("/api/pair", json={"code": code, "name": "Tel"})
    assert response.status == 200 and auth.devices()[0]["name"] == "Tel"


async def test_delete_device(client, connect, auth, token):
    ws, _ = await connect()
    device_id = auth.verify(token)
    assert (await client.delete(f"/editor/api/devices/{device_id}")).status == 200
    assert await next_of(ws, "unauthorized")
    assert auth.verify(token) is None
    assert (await client.delete("/editor/api/devices/yok")).status == 404
