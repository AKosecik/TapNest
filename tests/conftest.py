import pytest

from tapnest.auth import Auth
from tapnest.backends.base import ActionError, AudioState, Backend
from tapnest.config import ConfigStore, parse_layout
from tapnest.server import create_app

LAYOUT = {"pages": [{"id": "p1", "buttons": [
    {"id": "app", "label": "Safari", "emoji": "🌐", "type": "app",
     "targets": ["/Applications/Safari.app"]},
    {"id": "kisa", "label": "Kopyala", "emoji": "📋", "type": "shortcut",
     "modifiers": ["cmd"], "key": "c"},
]}]}


class FakeBackend(Backend):
    platform = "mac"

    def __init__(self):
        self.calls = []
        self.state = AudioState(40, False, False)
        self.fail = None

    def _call(self, *call):
        if self.fail:
            raise ActionError(self.fail)
        self.calls.append(call)

    def list_apps(self):
        return [{"name": "Safari", "path": "/Applications/Safari.app"}]

    def open_app(self, target):
        self._call("open_app", target)

    def send_shortcut(self, modifiers, key):
        self._call("shortcut", modifiers, key)

    def audio_state(self):
        return AudioState(self.state.volume, self.state.muted, self.state.mic_muted)

    def set_volume(self, value):
        self._call("volume", value)
        self.state.volume = value

    def set_muted(self, muted):
        self._call("mute", muted)
        self.state.muted = muted

    def set_mic_muted(self, muted):
        self._call("mic", muted)
        self.state.mic_muted = muted


@pytest.fixture
def store(tmp_path):
    s = ConfigStore(tmp_path)
    s.layout = parse_layout(LAYOUT)
    return s


@pytest.fixture
def auth(store):
    return Auth(store)


@pytest.fixture
def backend():
    return FakeBackend()


@pytest.fixture
def app(store, auth, backend):
    return create_app(store, auth, backend, poll_interval=0.05)


@pytest.fixture
async def client(aiohttp_client, app):
    return await aiohttp_client(app)


@pytest.fixture
def token(auth):
    return auth.pair(auth.new_code(), "iPad")


@pytest.fixture
def connect(client, token):
    async def _connect():
        ws = await client.ws_connect("/ws")
        await ws.send_json({"type": "auth", "token": token})
        hello = await ws.receive_json(timeout=2)
        assert hello["type"] == "hello"
        return ws, hello
    return _connect


async def next_of(ws, kind):
    while True:
        message = await ws.receive_json(timeout=2)
        if message["type"] == kind:
            return message
