import socket

from tapnest.__main__ import main


def test_port_in_use_exits_with_message(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("TAPNEST_HOME", str(tmp_path))
    with socket.socket() as busy:
        busy.bind(("0.0.0.0", 0))
        busy.listen()
        port = busy.getsockname()[1]
        assert main(["--port", str(port), "--no-browser"]) == 1
    assert "kullanımda" in capsys.readouterr().out
