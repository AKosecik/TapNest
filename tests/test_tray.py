import sys

from tapnest import tray


def test_child_command_for_source_run(monkeypatch):
    monkeypatch.delattr("sys.frozen", raising=False)
    assert tray.child_command(8765, 42) == [
        sys.executable, "-m", "tapnest", "--tray", "8765", "--parent", "42"]


def test_child_command_for_frozen_app(monkeypatch):
    monkeypatch.setattr("sys.frozen", True, raising=False)
    assert tray.child_command(9000, 7) == [sys.executable, "--tray", "9000", "--parent", "7"]


def test_tray_wanted_by_default_only_for_frozen_mac_app(monkeypatch):
    monkeypatch.setattr("sys.platform", "darwin")
    monkeypatch.delattr("sys.frozen", raising=False)
    assert tray.wanted(show=False, hide=False) is False
    assert tray.wanted(show=True, hide=False) is True
    monkeypatch.setattr("sys.frozen", True, raising=False)
    assert tray.wanted(show=False, hide=False) is True
    assert tray.wanted(show=False, hide=True) is False
    monkeypatch.setattr("sys.platform", "win32")
    assert tray.wanted(show=True, hide=False) is False


def test_main_runs_tray_child(monkeypatch):
    called = []
    monkeypatch.setattr("tapnest.tray.run", lambda port, parent, open_window=False: called.append((port, parent)))
    from tapnest.__main__ import main
    assert main(["--tray", "8123", "--parent", "55"]) == 0
    assert called == [(8123, 55)]


def test_window_command_for_source_and_frozen(monkeypatch):
    monkeypatch.delattr("sys.frozen", raising=False)
    assert tray.window_command(8765) == [sys.executable, "-m", "tapnest", "--window", "8765"]
    monkeypatch.setattr("sys.frozen", True, raising=False)
    assert tray.window_command(8765) == [sys.executable, "--window", "8765"]


def test_child_command_can_open_window(monkeypatch):
    monkeypatch.setattr("sys.frozen", True, raising=False)
    assert tray.child_command(8765, 3, open_window=True) == [
        sys.executable, "--tray", "8765", "--parent", "3", "--open-window"]


def test_main_runs_window(monkeypatch):
    called = []
    monkeypatch.setattr("tapnest.window.run", lambda port: called.append(port))
    from tapnest.__main__ import main
    assert main(["--window", "8123"]) == 0
    assert called == [8123]
