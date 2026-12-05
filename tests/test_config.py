import pytest

from tapnest.config import ConfigError, ConfigStore, parse_layout


def app_button(i, **extra):
    return {"id": f"b{i}", "label": "Safari", "emoji": "🌐", "type": "app",
            "target": "/Applications/Safari.app", **extra}


def shortcut_button(i=1, **extra):
    return {"id": f"s{i}", "label": "Kopyala", "emoji": "📋", "type": "shortcut",
            "modifiers": ["cmd"], "key": "c", **extra}


def test_new_store_has_one_empty_page(tmp_path):
    s = ConfigStore(tmp_path)
    assert len(s.layout.pages) == 1 and s.layout.pages[0].buttons == []


def test_roundtrip(tmp_path):
    s = ConfigStore(tmp_path)
    s.layout = parse_layout({"pages": [{"id": "p1", "buttons": [shortcut_button()]}]})
    s.mic_level = 70
    s.devices.append({"id": "d", "name": "iPad", "hash": "x"})
    s.save()
    again = ConfigStore(tmp_path)
    assert again.find_button("s1").key == "c"
    assert again.mic_level == 70 and again.devices[0]["name"] == "iPad"
    assert again.find_button("yok") is None


@pytest.mark.parametrize("pages", [
    [],
    [{"id": "p", "buttons": [app_button(i) for i in range(16)]}],
    [{"id": "p", "buttons": [app_button(1), app_button(1)]}],
    [{"id": "p", "buttons": [app_button(1, type="run")]}],
    [{"id": "p", "buttons": [app_button(1, target="")]}],
    [{"id": "p", "buttons": [shortcut_button(key="nope")]}],
    [{"id": "p", "buttons": [shortcut_button(modifiers=["hyper"])]}],
    [{"id": "p", "buttons": ["metin"]}],
])
def test_rejects_invalid(pages):
    with pytest.raises(ConfigError):
        parse_layout({"pages": pages})


@pytest.mark.parametrize("content", ["{yarım", '{"layout": 5}', "[]"])
def test_corrupt_file_is_kept_aside(tmp_path, content):
    (tmp_path / "config.json").write_text(content, encoding="utf-8")
    s = ConfigStore(tmp_path)
    assert (tmp_path / "config.json.bozuk").read_text(encoding="utf-8") == content
    assert len(s.layout.pages) == 1


def test_home_from_environment(tmp_path, monkeypatch):
    monkeypatch.setenv("TAPNEST_HOME", str(tmp_path))
    ConfigStore().save()
    assert (tmp_path / "config.json").exists()
