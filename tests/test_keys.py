import pytest
from pynput.keyboard import Key

from tapnest.backends.base import ActionError
from tapnest.backends.keys import send


class Controller:
    def __init__(self, fail_on=None):
        self.events, self.fail_on = [], fail_on

    def press(self, key):
        if key == self.fail_on:
            raise RuntimeError("olmadı")
        self.events.append(("down", key))

    def release(self, key):
        self.events.append(("up", key))


def test_order():
    c = Controller()
    send(["cmd", "shift"], "4", c)
    assert c.events == [("down", Key.cmd), ("down", Key.shift), ("down", "4"),
                        ("up", "4"), ("up", Key.shift), ("up", Key.cmd)]


def test_named_key():
    c = Controller()
    send([], "page_up", c)
    assert c.events == [("down", Key.page_up), ("up", Key.page_up)]


def test_modifiers_released_when_main_key_fails():
    c = Controller(fail_on="c")
    with pytest.raises(ActionError):
        send(["ctrl"], "c", c)
    assert c.events == [("down", Key.ctrl), ("up", Key.ctrl)]


def test_every_configurable_key_maps():
    from tapnest.config import KEYS
    for name in KEYS:
        send([], name, Controller())
