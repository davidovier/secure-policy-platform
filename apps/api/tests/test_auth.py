"""Tests for JWT authentication."""
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import pytest
from fastapi import HTTPException
from jose import jwt

from api.auth.jwt import JWTClaims, decode_jwt, get_current_user


class TestJWTDecode:
    """Test JWT decoding."""

    def test_decode_valid_token(self) -> None:
        """Should decode valid JWT and return claims."""
        secret = "test-secret-key-at-least-32-chars"
        payload = {
            "sub": "user-123",
            "team_id": "team-1",
            "role": "team",
            "exp": datetime.now(timezone.utc) + timedelta(hours=1),
        }
        token = jwt.encode(payload, secret, algorithm="HS256")

        with patch("api.auth.jwt.get_settings") as mock_settings:
            mock_settings.return_value.jwt_secret = secret
            claims = decode_jwt(token)

        assert claims.sub == "user-123"
        assert claims.team_id == "team-1"
        assert claims.role == "team"

    def test_decode_expired_token(self) -> None:
        """Should raise error for expired token."""
        secret = "test-secret-key-at-least-32-chars"
        payload = {
            "sub": "user-123",
            "team_id": "team-1",
            "role": "team",
            "exp": datetime.now(timezone.utc) - timedelta(hours=1),
        }
        token = jwt.encode(payload, secret, algorithm="HS256")

        with patch("api.auth.jwt.get_settings") as mock_settings:
            mock_settings.return_value.jwt_secret = secret
            with pytest.raises(HTTPException) as exc_info:
                decode_jwt(token)

        assert exc_info.value.status_code == 401

    def test_decode_invalid_token(self) -> None:
        """Should raise error for invalid token."""
        with patch("api.auth.jwt.get_settings") as mock_settings:
            mock_settings.return_value.jwt_secret = "secret"
            with pytest.raises(HTTPException) as exc_info:
                decode_jwt("invalid-token")

        assert exc_info.value.status_code == 401
