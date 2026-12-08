import pytest

from execution_host.server import Handler
from execution_host.security import HostError, validate_command


def _handler(headers=None):
    instance = object.__new__(Handler)
    instance.headers = headers or {}
    instance.expected_host = "127.0.0.1:8031"
    return instance


def test_service_bearer_token_required(monkeypatch):
    monkeypatch.delenv("ROOM_HOP_W14_TOKEN", raising=False)
    assert _handler({"Authorization": "Bearer anything"})._authorized() is False


def test_service_bearer_token_constant_match(monkeypatch):
    monkeypatch.setenv("ROOM_HOP_W14_TOKEN", "test-service-secret")
    assert _handler({"Authorization": "Bearer test-service-secret"})._authorized() is True
    assert _handler({"Authorization": "Bearer wrong"})._authorized() is False
    assert _handler({})._authorized() is False


def test_exact_host_binding():
    assert _handler({"Host": "127.0.0.1:8031"})._check_host() is True
    assert _handler({"Host": "attacker.example"})._check_host() is False


@pytest.mark.parametrize("command", [
    ["bash", "-c", "id"],
    ["sh", "-c", "id"],
])
def test_shell_execution_is_not_allowed(command):
    with pytest.raises(HostError, match="forbidden_executable"):
        validate_command(command)


def test_python_script_execution_remains_available():
    assert validate_command(["python3", "-c", "print('ok')"]) == [
        "python3", "-c", "print('ok')"
    ]
