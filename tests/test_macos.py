import pytest

from tapnest.backends.base import ActionError, AudioState
from tapnest.backends.macos import MacBackend
from tapnest.config import ConfigStore


class FakeOsa:
    """osascript'in ses komutlarını taklit eder."""

    def __init__(self, output=40, input=70, muted="false"):
        self.output, self.input, self.muted = output, input, muted
        self.calls = []

    def __call__(self, args):
        self.calls.append(args)
        script = args[-1]
        if script == "get volume settings":
            return (f"output volume:{self.output}, input volume:{self.input}, "
                    f"alert volume:100, output muted:{self.muted}\n")
        if script.startswith("set volume input volume "):
            self.input = int(script.rsplit(" ", 1)[1])
        if script.startswith("set volume output volume "):
            self.output = int(script.rsplit(" ", 1)[1])
        return ""


def make(tmp_path, osa=None, **kwargs):
    osa = osa or FakeOsa()
    return MacBackend(ConfigStore(tmp_path), run=osa, **kwargs), osa


def test_parses_audio_state(tmp_path):
    backend, _ = make(tmp_path)
    assert backend.audio_state() == AudioState(40, False, False)


def test_unsupported_device_gives_none(tmp_path):
    backend, _ = make(tmp_path, FakeOsa("missing value", "missing value", "missing value"))
    assert backend.audio_state() == AudioState(None, None, None)
    with pytest.raises(ActionError, match="desteklenmiyor"):
        backend.set_mic_muted(True)


def test_set_volume_clamps(tmp_path):
    backend, osa = make(tmp_path)
    backend.set_volume(150)
    assert osa.output == 100
    backend.set_volume(-5)
    assert osa.output == 0


def test_set_muted(tmp_path):
    backend, osa = make(tmp_path)
    backend.set_muted(True)
    assert osa.calls[-1][-1] == "set volume with output muted"
    backend.set_muted(False)
    assert osa.calls[-1][-1] == "set volume without output muted"


def test_mic_mute_twice_then_unmute_restores(tmp_path):
    backend, osa = make(tmp_path)
    backend.set_mic_muted(True)
    backend.set_mic_muted(True)
    assert osa.input == 0
    backend.set_mic_muted(False)
    assert osa.input == 70
    assert ConfigStore(tmp_path).mic_level == 70


def test_unmute_after_restart_without_saved_level(tmp_path):
    backend, osa = make(tmp_path, FakeOsa(input=0))
    backend.set_mic_muted(False)
    assert osa.input == 75


def test_missing_app_raises(tmp_path):
    backend, osa = make(tmp_path)
    with pytest.raises(ActionError, match="Uygulama bulunamadı"):
        backend.open_app("/yok/X.app")
    assert osa.calls == []


def test_open_app_uses_argument_list(tmp_path):
    app = tmp_path / "A B.app"
    app.mkdir()
    backend, osa = make(tmp_path)
    backend.open_app(str(app))
    assert osa.calls == [["/usr/bin/open", str(app)]]


def test_list_apps_sorted(tmp_path):
    for name in ("zed.app", "Arc.app", "not.txt"):
        (tmp_path / "apps" / name).mkdir(parents=True)
    backend, _ = make(tmp_path, app_dirs=[tmp_path / "apps", tmp_path / "yok"])
    assert [a["name"] for a in backend.list_apps()] == ["Arc", "zed"]


def test_shortcut_without_permission(tmp_path):
    backend, _ = make(tmp_path, trusted=lambda: False)
    assert "Erişilebilirlik" in backend.warnings()[0]
    with pytest.raises(ActionError, match="Erişilebilirlik"):
        backend.send_shortcut(["cmd"], "c")
