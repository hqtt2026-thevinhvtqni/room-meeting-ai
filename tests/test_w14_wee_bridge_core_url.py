from execution_host import wee_bridge


def test_grant_issuance_rejects_remote_http_before_sending_service_credential(monkeypatch):
    monkeypatch.setenv("ROOM_HOP_CORE_SERVICE_CREDENTIAL", "secret-that-must-not-leave")
    monkeypatch.setenv("ROOM_HOP_CORE_URL", "http://core.example:8000")
    monkeypatch.setattr(
        wee_bridge,
        "open_core_url",
        lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("credential must not be sent")),
    )

    result = wee_bridge.ExecutionHostBridge(transport=lambda *args: (503, b"{}")).invoke_for_work(
        "W70", {"timeout_seconds": 30}
    )

    assert result.status == "BLOCKED"
    assert result.blocker == "core_transport_must_use_https"


def test_grant_issuance_rejects_core_url_userinfo_before_sending_credential(monkeypatch):
    monkeypatch.setenv("ROOM_HOP_CORE_SERVICE_CREDENTIAL", "secret-that-must-not-leave")
    monkeypatch.setenv("ROOM_HOP_CORE_URL", "https://user:password@core.example:8000")
    monkeypatch.setattr(
        wee_bridge,
        "open_core_url",
        lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("credential must not be sent")),
    )

    result = wee_bridge.ExecutionHostBridge(transport=lambda *args: (503, b"{}")).invoke_for_work(
        "W70", {"timeout_seconds": 30}
    )

    assert result.status == "BLOCKED"
    assert result.blocker == "core_url_invalid"
