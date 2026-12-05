import asyncio
import threading
import time

import pytest

from tapnest import editor
from tapnest.backends.base import ActionError, Backend
from tapnest.backends.windows import WindowsBackend
from conftest import next_of


async def test_volume_drag_does_not_queue_up(connect, backend):
    def slow_volume(value):
        time.sleep(0.1)
        backend.calls.append(("volume", value))
        backend.state.volume = value

    backend.set_volume = slow_volume
    ws, _ = await connect()
    started = time.monotonic()
    for value in range(1, 21):
        await ws.send_json({"type": "volume", "value": value})
    await ws.send_json({"type": "press", "id": "app", "req": 1})
    assert (await next_of(ws, "result"))["ok"]
    assert time.monotonic() - started < 0.5, "tuş, ses kuyruğunun arkasında bekledi"
    while (await next_of(ws, "state"))["state"]["volume"] != 20:
        pass
    assert time.monotonic() - started < 0.8
    assert len([c for c in backend.calls if c[0] == "volume"]) <= 3


async def test_volume_error_reaches_sender_and_worker_recovers(connect, backend):
    ws, _ = await connect()
    backend.fail = "Ses ayarı yapılamadı"
    await ws.send_json({"type": "volume", "value": 10})
    assert (await next_of(ws, "result"))["error"] == "Ses ayarı yapılamadı"
    backend.fail = None
    await ws.send_json({"type": "volume", "value": 30})
    while (await next_of(ws, "state"))["state"]["volume"] != 30:
        pass


def test_mac_address_uses_bonjour_name(monkeypatch):
    monkeypatch.setattr(editor.sys, "platform", "darwin")
    monkeypatch.setattr(editor.socket, "gethostname", lambda: "DhcpAdi.hgw.local")
    monkeypatch.setattr(editor.subprocess, "check_output",
                        lambda args, **kw: "Benim-MacBook-Air\n")
    assert editor.lan_addresses(8765)[0] == "http://Benim-MacBook-Air.local:8765"


def test_mac_address_falls_back_when_scutil_fails(monkeypatch):
    def broken(args, **kw):
        raise OSError("yok")

    monkeypatch.setattr(editor.sys, "platform", "darwin")
    monkeypatch.setattr(editor.socket, "gethostname", lambda: "Ev.local")
    monkeypatch.setattr(editor.subprocess, "check_output", broken)
    assert editor.lan_addresses(8765)[0] == "http://Ev.local:8765"


def test_windows_audio_uses_one_initialised_thread():
    inits, threads = [], []

    class Endpoint:
        def __init__(self):
            threads.append(threading.get_ident())

        def GetMasterVolumeLevelScalar(self):
            return 0.5

        def GetMute(self):
            return 0

        def SetMasterVolumeLevelScalar(self, value, context):
            pass

        def SetMute(self, value, context):
            pass

    backend = WindowsBackend(app_dirs=[], endpoint=lambda microphone: Endpoint(),
                             com_init=lambda: inits.append(threading.get_ident()))

    def use():
        assert backend.audio_state().volume == 50
        backend.set_volume(10)
        backend.set_muted(True)
        backend.set_mic_muted(True)

    workers = [threading.Thread(target=use) for _ in range(3)]
    for worker in workers:
        worker.start()
    for worker in workers:
        worker.join()
    assert len(inits) == 1 and set(threads) == set(inits)


def test_windows_audio_failure_is_action_error():
    def missing(microphone):
        raise RuntimeError("aygıt yok")

    backend = WindowsBackend(app_dirs=[], endpoint=missing, com_init=lambda: None)
    assert backend.audio_state().volume is None
    with pytest.raises(ActionError, match="Ses ayarı"):
        backend.set_volume(1)


def test_key_missing_from_layout_is_not_sent(monkeypatch):
    sent = []
    monkeypatch.setattr("tapnest.backends.keys.send", lambda *a: sent.append(a))

    class Layout(Backend):
        def unsupported_keys(self):
            return ["["]

    with pytest.raises(ActionError, match="klavye düzeninde"):
        Layout().send_shortcut(["cmd"], "[")
    Layout().send_shortcut(["cmd"], "c")
    assert sent == [(["cmd"], "c")]


def test_punctuation_check_ignores_letters_and_named_keys():
    from tapnest.backends.keys import unsupported
    assert unsupported(lambda char: char != "[") == ["["]
    assert unsupported(lambda char: False) == ["-", "=", "[", "]", ";", "'", ",", ".", "/", "\\"]


async def test_editor_hides_unsupported_keys(client, backend):
    backend.unsupported_keys = lambda: ["[", ";"]
    keys = (await (await client.get("/editor/api/state")).json())["keys"]
    assert "[" not in keys and ";" not in keys and "c" in keys
