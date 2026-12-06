import plistlib
from pathlib import Path

import pytest

from tapnest import autostart
from tapnest.__main__ import main


class Run:
    def __init__(self, failures=0):
        self.calls, self.failures = [], failures

    def __call__(self, args):
        self.calls.append(args)
        if args[1] == "bootstrap" and self.failures:
            self.failures -= 1
            return 5
        return 0


class Registry(dict):
    def set(self, name, value):
        self[name] = value

    def delete(self, name):
        self.pop(name, None)


def test_mac_enable_writes_agent_and_starts(tmp_path):
    run = Run()
    python = "/Users/a b/venv/bin/python"
    autostart.enable_mac(8765, python, tmp_path / "log", tmp_path / "agents", run, uid=501)
    plist = tmp_path / "agents" / "com.tapnest.plist"
    data = plistlib.loads(plist.read_bytes())
    assert data["ProgramArguments"] == [python, "-m", "tapnest", "--no-browser", "--port", "8765"]
    assert data["RunAtLoad"] is True and "KeepAlive" not in data
    assert data["StandardErrorPath"].endswith("tapnest.log")
    assert [c[1] for c in run.calls] == ["bootout", "bootstrap"]
    assert run.calls[1][2:] == ["gui/501", str(plist)]


def test_mac_enable_retries_bootstrap(tmp_path):
    run = Run(failures=2)
    autostart.enable_mac(8765, "py", tmp_path, tmp_path, run, uid=501, wait=lambda s: None)
    assert [c[1] for c in run.calls].count("bootstrap") == 3


def test_mac_enable_reports_failure(tmp_path):
    with pytest.raises(RuntimeError, match="başlatılamadı"):
        autostart.enable_mac(8765, "py", tmp_path, tmp_path, Run(failures=99), uid=501,
                             wait=lambda s: None)


def test_mac_disable(tmp_path):
    run = Run()
    autostart.enable_mac(8765, "py", tmp_path, tmp_path, run, uid=501)
    autostart.disable_mac(tmp_path, run, uid=501)
    assert not (tmp_path / "com.tapnest.plist").exists()
    assert run.calls[-1][1] == "bootout"
    autostart.disable_mac(tmp_path, run, uid=501)  # ikinci kez de sorunsuz


def test_windows_enable_and_disable(tmp_path):
    (tmp_path / "pythonw.exe").write_text("")
    registry, started = Registry(), []
    autostart.enable_windows(9000, str(tmp_path / "python.exe"), registry, started.append)
    pythonw = str(tmp_path / "pythonw.exe")
    assert registry["TapNest"] == f'"{pythonw}" -m tapnest --no-browser --port 9000'
    assert started == [[pythonw, "-m", "tapnest", "--no-browser", "--port", "9000"]]
    autostart.disable_windows(registry)
    assert registry == {}


@pytest.mark.parametrize("mode,expected", [("on", ("on", 9000)), ("off", ("off",))])
def test_cli_switch(monkeypatch, tmp_path, mode, expected):
    calls = []
    monkeypatch.setenv("TAPNEST_HOME", str(tmp_path))
    monkeypatch.setattr(autostart, "enable", lambda port: calls.append(("on", port)))
    monkeypatch.setattr(autostart, "disable", lambda: calls.append(("off",)))
    assert main(["--autostart", mode, "--port", "9000"]) == 0
    assert calls == [expected]


def test_cli_reports_failure(monkeypatch, capsys):
    def fail(port):
        raise RuntimeError("Otomatik başlatılamadı")

    monkeypatch.setattr(autostart, "enable", fail)
    assert main(["--autostart", "on"]) == 1
    assert "başlatılamadı" in capsys.readouterr().out


def test_without_console_logs_to_file(monkeypatch, tmp_path):
    """pythonw'de stdout/stderr yoktur."""
    import sys

    from tapnest.__main__ import ensure_streams
    monkeypatch.setenv("TAPNEST_HOME", str(tmp_path))
    monkeypatch.setattr(sys, "stdout", None)
    monkeypatch.setattr(sys, "stderr", None)
    ensure_streams()
    print("merhaba", flush=True)
    assert "merhaba" in (tmp_path / "tapnest.log").read_text(encoding="utf-8")
    sys.stdout.close()


def test_install_scripts():
    root = Path(__file__).parent.parent
    for name in ("kur-mac.command", "kaldir-mac.command", "kur-windows.bat", "kaldir-windows.bat"):
        text = (root / name).read_bytes()
        assert b"--autostart" in text, name
        if name.endswith(".bat"):
            assert text.isascii(), name  # eski konsolda bozuk harf olmasın
        else:
            assert (root / name).stat().st_mode & 0o111, name


def test_frozen_app_is_started_without_dash_m(tmp_path, monkeypatch):
    monkeypatch.setattr("sys.frozen", True, raising=False)
    app = "/Applications/TapNest.app/Contents/MacOS/TapNest"
    autostart.enable_mac(8765, app, tmp_path / "log", tmp_path / "agents", Run(), uid=501)
    data = plistlib.loads((tmp_path / "agents" / "com.tapnest.plist").read_bytes())
    assert data["ProgramArguments"] == [app, "--no-browser", "--port", "8765"]


def test_mac_enabled_follows_agent_file(tmp_path):
    assert autostart.enabled_mac(tmp_path) is False
    autostart.enable_mac(8765, "/x/python", tmp_path / "log", tmp_path, Run(), uid=501)
    assert autostart.enabled_mac(tmp_path) is True
    autostart.disable_mac(tmp_path, Run(), uid=501)
    assert autostart.enabled_mac(tmp_path) is False
