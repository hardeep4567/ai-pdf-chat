from datetime import datetime, timedelta, timezone
from hashlib import sha256
from uuid import uuid4

import jwt
from pwdlib import PasswordHash

from app.core.config import settings
from app.models.refresh_session import RefreshSession


password_hasher = PasswordHash.recommended()


def validate_auth_settings() -> None:
    if len(settings.JWT_SECRET_KEY.encode("utf-8")) < 32:
        raise RuntimeError(
            "JWT_SECRET_KEY must be configured with at least 32 bytes."
        )
    if settings.ACCESS_TOKEN_EXPIRE_MINUTES <= 0:
        raise RuntimeError("ACCESS_TOKEN_EXPIRE_MINUTES must be positive.")
    if settings.REFRESH_TOKEN_EXPIRE_DAYS <= 0:
        raise RuntimeError("REFRESH_TOKEN_EXPIRE_DAYS must be positive.")


def hash_password(password: str) -> str:
    return password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    return password_hasher.verify(password, password_hash)


def hash_refresh_token(token: str) -> str:
    return sha256(token.encode("utf-8")).hexdigest()


def create_access_token(user_id: int) -> str:
    now = datetime.now(timezone.utc)
    return jwt.encode(
        {
            "sub": str(user_id),
            "token_type": "access",
            "iat": now,
            "exp": now + timedelta(
                minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
            ),
            "jti": str(uuid4()),
        },
        settings.JWT_SECRET_KEY,
        algorithm="HS256",
    )


def create_refresh_session(
    user_id: int,
    family_id: str | None = None,
) -> tuple[str, RefreshSession]:
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    session_family_id = family_id or str(uuid4())
    token = jwt.encode(
        {
            "sub": str(user_id),
            "token_type": "refresh",
            "family_id": session_family_id,
            "iat": now,
            "exp": expires_at,
            "jti": str(uuid4()),
        },
        settings.JWT_SECRET_KEY,
        algorithm="HS256",
    )
    session = RefreshSession(
        user_id=user_id,
        family_id=session_family_id,
        token_hash=hash_refresh_token(token),
        expires_at=expires_at.replace(tzinfo=None),
    )
    return token, session


def decode_token(token: str, expected_type: str) -> dict:
    payload = jwt.decode(
        token,
        settings.JWT_SECRET_KEY,
        algorithms=["HS256"],
    )
    if payload.get("token_type") != expected_type:
        raise jwt.InvalidTokenError("Unexpected token type.")
    return payload
