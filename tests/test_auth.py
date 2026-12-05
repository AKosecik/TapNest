import pytest

from tapnest.auth import Auth
from tapnest.config import ConfigStore


class Clock:
    now = 1000.0

    def __call__(self):
        return self.now


@pytest.fixture
def store(tmp_path):
    return ConfigStore(tmp_path)


@pytest.fixture
def clock():
    return Clock()


@pytest.fixture
def auth(store, clock):
    return Auth(store, clock)


def wrong(code):
    return "000000" if code != "000000" else "111111"


def test_pair_then_verify(auth, store):
    token = auth.pair(auth.new_code(), "iPad")
    device_id = auth.verify(token)
    assert device_id and auth.devices() == [{"id": device_id, "name": "iPad"}]
    assert Auth(ConfigStore(store.home)).verify(token) == device_id
    assert auth.verify("uydurma") is None


def test_code_is_six_digits_single_use(auth):
    code = auth.new_code()
    assert len(code) == 6 and code.isdigit()
    assert auth.pair(code, "a")
    assert auth.pair(code, "b") is None


def test_code_expires_after_120s(auth, clock):
    code = auth.new_code()
    clock.now += 121
    assert auth.pair(code, "a") is None


def test_five_wrong_attempts_cancel_code(auth):
    code = auth.new_code()
    for _ in range(5):
        assert auth.pair(wrong(code), "a") is None
    assert auth.pair(code, "a") is None


def test_four_wrong_attempts_keep_code(auth):
    code = auth.new_code()
    for _ in range(4):
        auth.pair(wrong(code), "a")
    assert auth.pair(code, "a")


def test_pair_without_code_fails(auth):
    assert auth.pair("123456", "a") is None
    assert auth.pair("", "a") is None
    assert auth.pair("١٢٣٤٥٦", "a") is None


def test_revoke(auth):
    token = auth.pair(auth.new_code(), "a")
    assert auth.revoke(auth.verify(token)) is True
    assert auth.verify(token) is None
    assert auth.revoke("yok") is False


def test_token_not_stored_in_plain(auth, store):
    token = auth.pair(auth.new_code(), "a")
    assert token not in store.path.read_text(encoding="utf-8")


def test_name_is_trimmed_and_defaulted(auth):
    auth.pair(auth.new_code(), "  ")
    auth.pair(auth.new_code(), "x" * 200)
    names = [d["name"] for d in auth.devices()]
    assert names[0] == "Cihaz" and len(names[1]) == 40
