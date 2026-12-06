import json

from aiohttp import WSMsgType

from tapnest.backends.base import ActionError, AudioState
from tapnest.server import HUB
from conftest import next_of


async def test_pair_endpoint(client, auth):
    code = auth.new_code()
    bad = "000000" if code != "000000" else "111111"
    assert (await client.post("/api/pair", json={"code": bad, "name": "x"})).status == 403
    good = await client.post("/api/pair", json={"code": code, "name": "x"})
    assert good.status == 200 and auth.verify((await good.json())["token"])
    assert (await client.post("/api/pair", data="bozuk")).status == 400
    assert (await client.post("/api/pair", json=[1])).status == 400


async def test_ws_rejects_bad_token(client, backend):
    ws = await client.ws_connect("/ws")
    await ws.send_json({"type": "auth", "token": "uydurma"})
    assert (await ws.receive_json(timeout=2))["type"] == "unauthorized"
    assert (await ws.receive(timeout=2)).type in (WSMsgType.CLOSE, WSMsgType.CLOSED)
    assert backend.calls == []


async def test_command_before_auth_ignored(client, backend):
    ws = await client.ws_connect("/ws")
    await ws.send_json({"type": "press", "id": "app", "req": 1})
    assert (await ws.receive_json(timeout=2))["type"] == "unauthorized"
    assert backend.calls == []


async def test_hello_hides_targets(connect):
    ws, hello = await connect()
    assert hello["layout"]["pages"][0]["buttons"][0] == {"id": "app", "label": "Safari", "emoji": "🌐"}
    text = json.dumps(hello)
    assert "Applications" not in text and "modifiers" not in text and "target" not in text and "targets" not in text
    assert hello["state"] == {"volume": 40, "muted": False, "mic_muted": False}


async def test_press_runs_stored_action(connect, backend):
    ws, _ = await connect()
    await ws.send_json({"type": "press", "id": "app", "req": 1})
    assert await next_of(ws, "result") == {"type": "result", "req": 1, "id": "app", "ok": True, "error": None}
    await ws.send_json({"type": "press", "id": "kisa", "req": 2})
    assert (await next_of(ws, "result"))["ok"]
    assert backend.calls == [("open_app", "/Applications/Safari.app"), ("shortcut", ["cmd"], "c")]


async def test_press_unknown_button(connect):
    ws, _ = await connect()
    await ws.send_json({"type": "press", "id": "silinmis", "req": 1})
    result = await next_of(ws, "result")
    assert (result["ok"], result["error"]) == (False, "Tuş bulunamadı")
    await ws.send_json({"type": "press", "id": "app", "req": 2})
    assert (await next_of(ws, "result"))["ok"]


async def test_action_error_reported(connect, backend):
    ws, _ = await connect()
    backend.fail = "Uygulama bulunamadı"
    await ws.send_json({"type": "press", "id": "app", "req": 1})
    assert (await next_of(ws, "result"))["error"] == "Uygulama bulunamadı"


async def test_unexpected_error_reported(connect, backend):
    ws, _ = await connect()
    backend.open_app = lambda target: 1 / 0
    await ws.send_json({"type": "press", "id": "app", "req": 1})
    assert (await next_of(ws, "result"))["error"] == "Beklenmeyen hata"


async def test_client_cannot_inject_target(connect, backend):
    ws, _ = await connect()
    await ws.send_json({"type": "press", "id": "app", "req": 1, "target": "/tmp/kotu.app"})
    await next_of(ws, "result")
    assert backend.calls == [("open_app", "/Applications/Safari.app")]


async def test_audio_commands(connect, backend):
    ws, _ = await connect()
    await ws.send_json({"type": "volume", "value": 55})
    assert (await next_of(ws, "state"))["state"]["volume"] == 55
    await ws.send_json({"type": "mute", "value": True})
    assert (await next_of(ws, "state"))["state"]["muted"] is True
    await ws.send_json({"type": "mic", "value": True})
    assert (await next_of(ws, "state"))["state"]["mic_muted"] is True
    assert backend.calls == [("volume", 55), ("mute", True), ("mic", True)]


async def test_bad_messages_do_not_close(connect, backend):
    ws, _ = await connect()
    for raw in ("{bozuk", "[1]", '{"type":"volume","value":"abc"}', '{"type":"volume","value":NaN}',
                '{"type":"mic","value":"false"}', '{"type":"press","id":["a"]}', '{"type":"?"}'):
        await ws.send_str(raw)
    await ws.send_json({"type": "press", "id": "app", "req": 9})
    while (await next_of(ws, "result"))["req"] != 9:
        pass
    assert backend.calls == [("open_app", "/Applications/Safari.app")]


async def test_external_change_broadcast(connect, backend):
    ws, _ = await connect()
    backend.state = AudioState(10, True, True)
    assert (await next_of(ws, "state"))["state"] == {"volume": 10, "muted": True, "mic_muted": True}


async def test_revoke_kicks_open_socket(connect, app, auth, token):
    ws, _ = await connect()
    device_id = auth.verify(token)
    auth.revoke(device_id)
    await app[HUB].kick(device_id)
    assert (await next_of(ws, "unauthorized"))
    assert (await ws.receive(timeout=2)).type in (WSMsgType.CLOSE, WSMsgType.CLOSED)


async def test_press_opens_every_app(connect, backend, store):
    store.find_button("app").targets = ["/Applications/Safari.app", "/System/Applications/Notes.app",
                                        "/System/Applications/Calendar.app"]
    ws, _ = await connect()
    await ws.send_json({"type": "press", "id": "app", "req": 1})
    assert (await next_of(ws, "result"))["ok"]
    assert sorted(backend.calls) == sorted(("open_app", t) for t in store.find_button("app").targets)


async def test_press_reports_failed_apps_but_opens_the_rest(connect, backend, store):
    store.find_button("app").targets = ["/Applications/Safari.app", "/yok/Eksik.app", "/System/Applications/Notes.app"]

    def open_app(target):
        if "Eksik" in target:
            raise ActionError("Uygulama bulunamadı")
        backend.calls.append(("open_app", target))
    backend.open_app = open_app
    ws, _ = await connect()
    await ws.send_json({"type": "press", "id": "app", "req": 1})
    result = await next_of(ws, "result")
    assert result["ok"] is False and result["error"] == "Eksik: Uygulama bulunamadı"
    assert sorted(backend.calls) == [("open_app", "/Applications/Safari.app"),
                                     ("open_app", "/System/Applications/Notes.app")]
