"""Unit tests for security utilities."""
import pytest
from app.core.security import (
    hash_password, verify_password,
    create_access_token, create_refresh_token, decode_token,
    generate_api_key, generate_invite_token,
)
from jose import JWTError


class TestPasswordHashing:
    def test_hash_and_verify(self):
        pw = "supersecret123"
        h  = hash_password(pw)
        assert verify_password(pw, h)

    def test_wrong_password_fails(self):
        h = hash_password("correct")
        assert not verify_password("wrong", h)

    def test_hashes_are_unique(self):
        h1 = hash_password("same")
        h2 = hash_password("same")
        assert h1 != h2  # bcrypt adds salt


class TestJWT:
    def test_access_token_roundtrip(self):
        token = create_access_token("user-123")
        payload = decode_token(token)
        assert payload["sub"] == "user-123"
        assert payload["type"] == "access"

    def test_refresh_token_roundtrip(self):
        token = create_refresh_token("user-456")
        payload = decode_token(token)
        assert payload["sub"] == "user-456"
        assert payload["type"] == "refresh"

    def test_access_token_has_jti(self):
        token = create_access_token("u1")
        payload = decode_token(token)
        assert "jti" in payload

    def test_access_token_with_extra(self):
        token = create_access_token("u1", extra={"role": "admin"})
        payload = decode_token(token)
        assert payload["role"] == "admin"

    def test_tampered_token_raises(self):
        token = create_access_token("u1")
        tampered = token[:-5] + "XXXXX"
        with pytest.raises(JWTError):
            decode_token(tampered)


class TestApiKeyGeneration:
    def test_generates_two_values(self):
        full_key, display = generate_api_key("prod")
        assert full_key.startswith("prod_")
        assert "••••" in display

    def test_keys_are_unique(self):
        k1, _ = generate_api_key()
        k2, _ = generate_api_key()
        assert k1 != k2

    def test_invite_token_is_urlsafe(self):
        token = generate_invite_token()
        import re
        assert re.match(r'^[A-Za-z0-9_-]+$', token)
