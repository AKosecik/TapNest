import pytest

from tapnest.backends.base import ActionError
from tapnest.backends.windows import WindowsBackend


def test_list_apps_sorted(tmp_path):
    for rel in ("Zed.lnk", "Araçlar/Arc.lnk", "oku.txt"):
        path = tmp_path / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("")
    backend = WindowsBackend(app_dirs=[tmp_path, tmp_path / "yok"])
    assert [a["name"] for a in backend.list_apps()] == ["Arc", "Zed"]


def test_open_app(tmp_path):
    opened = []
    link = tmp_path / "Zed.lnk"
    link.write_text("")
    backend = WindowsBackend(app_dirs=[], start=opened.append)
    backend.open_app(str(link))
    assert opened == [str(link)]
    with pytest.raises(ActionError, match="Uygulama bulunamadı"):
        backend.open_app(str(tmp_path / "yok.lnk"))
