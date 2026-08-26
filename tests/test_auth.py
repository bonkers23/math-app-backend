"""
Integration tests for the authentication endpoints.
Run with: pytest -v
"""


def _register_payload(**overrides):
    payload = {
        "username": "math_wizard",
        "email": "wizard@example.com",
        "password": "StrongPass123",
        "full_name": "Math Wizard",
    }
    payload.update(overrides)
    return payload


class TestRegister:
    def test_register_success(self, client):
        resp = client.post("/api/v1/auth/register", json=_register_payload())
        assert resp.status_code == 201
        data = resp.json()
        assert data["username"] == "math_wizard"
        assert data["email"] == "wizard@example.com"
        assert "password" not in data
        assert "hashed_password" not in data
        assert data["level"] == 1
        assert data["total_xp"] == 0

    def test_register_duplicate_username(self, client):
        client.post("/api/v1/auth/register", json=_register_payload())
        resp = client.post(
            "/api/v1/auth/register",
            json=_register_payload(email="different@example.com"),
        )
        assert resp.status_code == 409

    def test_register_duplicate_email(self, client):
        client.post("/api/v1/auth/register", json=_register_payload())
        resp = client.post(
            "/api/v1/auth/register",
            json=_register_payload(username="different_user"),
        )
        assert resp.status_code == 409

    def test_register_weak_password(self, client):
        resp = client.post(
            "/api/v1/auth/register", json=_register_payload(password="weak")
        )
        assert resp.status_code == 422

    def test_register_invalid_email(self, client):
        resp = client.post(
            "/api/v1/auth/register", json=_register_payload(email="not-an-email")
        )
        assert resp.status_code == 422

    def test_register_invalid_username_chars(self, client):
        resp = client.post(
            "/api/v1/auth/register", json=_register_payload(username="bad name!")
        )
        assert resp.status_code == 422


class TestLogin:
    def test_login_with_username(self, client):
        client.post("/api/v1/auth/register", json=_register_payload())
        resp = client.post(
            "/api/v1/auth/login",
            json={"identifier": "math_wizard", "password": "StrongPass123"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["token_type"] == "bearer"

    def test_login_with_email(self, client):
        client.post("/api/v1/auth/register", json=_register_payload())
        resp = client.post(
            "/api/v1/auth/login",
            json={"identifier": "wizard@example.com", "password": "StrongPass123"},
        )
        assert resp.status_code == 200

    def test_login_wrong_password(self, client):
        client.post("/api/v1/auth/register", json=_register_payload())
        resp = client.post(
            "/api/v1/auth/login",
            json={"identifier": "math_wizard", "password": "WrongPassword1"},
        )
        assert resp.status_code == 401

    def test_login_nonexistent_user(self, client):
        resp = client.post(
            "/api/v1/auth/login",
            json={"identifier": "ghost", "password": "WhateverPass1"},
        )
        assert resp.status_code == 401

    def test_account_lockout_after_max_attempts(self, client):
        client.post("/api/v1/auth/register", json=_register_payload())
        for _ in range(5):
            client.post(
                "/api/v1/auth/login",
                json={"identifier": "math_wizard", "password": "WrongPassword1"},
            )
        resp = client.post(
            "/api/v1/auth/login",
            json={"identifier": "math_wizard", "password": "StrongPass123"},
        )
        assert resp.status_code == 423


class TestMe:
    def test_get_me_requires_auth(self, client):
        resp = client.get("/api/v1/auth/me")
        assert resp.status_code == 401

    def test_get_me_with_valid_token(self, client):
        client.post("/api/v1/auth/register", json=_register_payload())
        login_resp = client.post(
            "/api/v1/auth/login",
            json={"identifier": "math_wizard", "password": "StrongPass123"},
        )
        token = login_resp.json()["access_token"]
        resp = client.get(
            "/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"}
        )
        assert resp.status_code == 200
        assert resp.json()["username"] == "math_wizard"


class TestRefreshAndLogout:
    def _login(self, client):
        client.post("/api/v1/auth/register", json=_register_payload())
        resp = client.post(
            "/api/v1/auth/login",
            json={"identifier": "math_wizard", "password": "StrongPass123"},
        )
        return resp.json()

    def test_refresh_token_rotation(self, client):
        tokens = self._login(client)
        resp = client.post(
            "/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]}
        )
        assert resp.status_code == 200
        new_tokens = resp.json()
        assert new_tokens["access_token"] != tokens["access_token"]

        # Old refresh token should now be revoked (rotation).
        reuse_resp = client.post(
            "/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]}
        )
        assert reuse_resp.status_code == 401

    def test_logout_revokes_token(self, client):
        tokens = self._login(client)
        logout_resp = client.post(
            "/api/v1/auth/logout", json={"refresh_token": tokens["refresh_token"]}
        )
        assert logout_resp.status_code == 200

        refresh_resp = client.post(
            "/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]}
        )
        assert refresh_resp.status_code == 401
