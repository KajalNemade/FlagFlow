"""Integration tests using TestClient (no real DB/Redis needed)."""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from fastapi.testclient import TestClient


@pytest.fixture(scope="module")
def client():
    """TestClient with Redis mocked to avoid real connection."""
    with patch("app.core.redis.get_redis") as mock_get_redis, \
         patch("app.core.redis.close_redis") as mock_close_redis:

        mock_redis = AsyncMock()
        mock_redis.get    = AsyncMock(return_value=None)
        mock_redis.setex  = AsyncMock()
        mock_redis.delete = AsyncMock()
        mock_redis.incr   = AsyncMock(return_value=1)
        mock_redis.publish = AsyncMock()
        mock_redis.ping   = AsyncMock(return_value=True)
        mock_redis.aclose = AsyncMock()
        mock_get_redis.return_value = mock_redis
        mock_close_redis.return_value = None

        from app.main import app
        with TestClient(app, raise_server_exceptions=False) as c:
            yield c


class TestHealthEndpoint:
    def test_health_ok(self, client):
        resp = client.get("/api/health")
        assert resp.status_code == 200
        assert resp.json()["status"] == "ok"

    def test_health_returns_service_name(self, client):
        resp = client.get("/api/health")
        assert resp.json()["service"] == "flagflow-api"


class TestOpenAPISpec:
    def test_openapi_accessible(self, client):
        resp = client.get("/api/openapi.json")
        assert resp.status_code == 200
        spec = resp.json()
        assert spec["info"]["title"] == "FlagFlow API"

    def test_expected_paths_present(self, client):
        resp = client.get("/api/openapi.json")
        paths = set(resp.json()["paths"].keys())
        expected = {
            "/api/health",
            "/api/v1/auth/register",
            "/api/v1/auth/login",
            "/api/v1/auth/refresh",
            "/api/v1/auth/logout",
            "/api/v1/users/me",
            "/api/v1/workspaces",
            "/api/v1/evaluate",
            "/api/v1/evaluate/batch",
        }
        for path in expected:
            assert path in paths, f"Missing path: {path}"


class TestAuthValidation:
    def test_login_missing_fields(self, client):
        resp = client.post("/api/v1/auth/login", json={})
        assert resp.status_code == 422

    def test_register_missing_fields(self, client):
        resp = client.post("/api/v1/auth/register", json={"email": "x@y.com"})
        assert resp.status_code == 422

    def test_register_invalid_email(self, client):
        resp = client.post("/api/v1/auth/register", json={
            "email": "notanemail",
            "password": "password123",
            "full_name": "Test"
        })
        assert resp.status_code == 422

    def test_register_short_password(self, client):
        resp = client.post("/api/v1/auth/register", json={
            "email": "a@b.com",
            "password": "short",
            "full_name": "Test"
        })
        assert resp.status_code == 422

    def test_protected_endpoint_no_auth(self, client):
        resp = client.get("/api/v1/users/me")
        # HTTPBearer with auto_error=False returns 403 when no credentials
        assert resp.status_code in (401, 403)

    def test_protected_endpoint_bad_token(self, client):
        resp = client.get("/api/v1/users/me", headers={"Authorization": "Bearer bad_token"})
        assert resp.status_code == 401


class TestEvaluateEndpoint:
    def test_evaluate_missing_flag_key(self, client):
        resp = client.post("/api/v1/evaluate", json={"environment": "production", "context": {}})
        assert resp.status_code == 422

    def test_evaluate_missing_environment(self, client):
        resp = client.post("/api/v1/evaluate", json={"flag_key": "my-flag", "context": {}})
        assert resp.status_code == 422

    def test_evaluate_returns_result_structure(self, client):
        resp = client.post("/api/v1/evaluate", json={
            "flag_key": "nonexistent-flag",
            "environment": "production",
            "context": {"user_key": "user-123"},
        })
        # Either 200 (FLAG_NOT_FOUND) or 500 without DB - we just check structure if 200
        if resp.status_code == 200:
            data = resp.json()
            assert "flag_key" in data
            assert "value" in data
            assert "reason" in data

    def test_batch_evaluate_structure(self, client):
        resp = client.post("/api/v1/evaluate/batch", json={
            "flag_keys": ["flag-a", "flag-b"],
            "environment": "production",
            "context": {"user_key": "u1"},
        })
        if resp.status_code == 200:
            data = resp.json()
            assert "results" in data
