from fastapi.testclient import TestClient

from app.main import app


class _FakeLdap:
    def authenticate(self, username: str, password: str):
        return True, "ok"


def test_rate_limit_user_ip(monkeypatch):
    # Override LDAP service
    from app import main as main_mod

    main_mod.app.dependency_overrides[main_mod.get_ldap_service] = lambda: _FakeLdap()

    # Tighten limits for the test
    main_mod.settings.rate_limit_ip_count = 100  # ensure IP limit doesn't trigger first
    main_mod.settings.rate_limit_user_ip_count = 2
    main_mod.settings.rate_limit_user_ip_window_seconds = 60

    client = TestClient(main_mod.app)

    payload = {"username": "alice", "password": "x"}
    r1 = client.post("/auth/check", json=payload)
    r2 = client.post("/auth/check", json=payload)
    r3 = client.post("/auth/check", json=payload)

    assert r1.status_code == 200
    assert r2.status_code == 200
    assert r3.status_code == 429
