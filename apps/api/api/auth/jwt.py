"""JWT authentication utilities."""
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from pydantic import BaseModel

from api.config import get_settings

security = HTTPBearer()


class JWTClaims(BaseModel):
    """JWT token claims."""

    sub: str
    team_id: str
    role: str  # admin, team, readonly


def decode_jwt(token: str) -> JWTClaims:
    """Decode and validate JWT token."""
    settings = get_settings()

    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret,
            algorithms=["HS256"],
        )
        return JWTClaims(
            sub=payload["sub"],
            team_id=payload["team_id"],
            role=payload["role"],
        )
    except JWTError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid token: {e}",
            headers={"WWW-Authenticate": "Bearer"},
        )


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(security)],
) -> JWTClaims:
    """FastAPI dependency to get current authenticated user."""
    return decode_jwt(credentials.credentials)


def require_role(*allowed_roles: str):
    """Create dependency that requires specific roles."""

    async def check_role(
        current_user: Annotated[JWTClaims, Depends(get_current_user)],
    ) -> JWTClaims:
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{current_user.role}' not allowed. Required: {allowed_roles}",
            )
        return current_user

    return check_role
