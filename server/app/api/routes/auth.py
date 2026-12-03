from datetime import datetime, timezone

import jwt
from fastapi import APIRouter, Cookie, Depends, HTTPException, Response, status
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.core.config import settings
from app.core.database import get_db
from app.models.refresh_session import RefreshSession
from app.models.user import User
from app.schemas.auth import (
    AuthResponse,
    LoginRequest,
    SignupRequest,
    UserResponse,
)
from app.services.auth_service import (
    create_access_token,
    create_refresh_session,
    decode_token,
    hash_password,
    hash_refresh_token,
    password_hasher,
    validate_auth_settings,
    verify_password,
)


router = APIRouter(prefix="/auth", tags=["Authentication"])
REFRESH_COOKIE_NAME = "refresh_token"
REFRESH_COOKIE_PATH = "/api/v1/auth"
INVALID_CREDENTIALS = "Invalid email or password."
_DUMMY_PASSWORD_HASH = password_hasher.hash("not-a-real-account-password")


def _set_refresh_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        key=REFRESH_COOKIE_NAME,
        value=token,
        max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60,
        httponly=True,
        secure=settings.AUTH_COOKIE_SECURE,
        samesite="lax",
        path=REFRESH_COOKIE_PATH,
    )


def _clear_refresh_cookie(response: Response) -> None:
    response.delete_cookie(
        key=REFRESH_COOKIE_NAME,
        path=REFRESH_COOKIE_PATH,
        httponly=True,
        secure=settings.AUTH_COOKIE_SECURE,
        samesite="lax",
    )


def _issue_session(db: Session, user: User) -> tuple[str, str]:
    access_token = create_access_token(user.id)
    refresh_token, refresh_session = create_refresh_session(user.id)
    db.add(refresh_session)
    return access_token, refresh_token


def _authentication_error() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=INVALID_CREDENTIALS,
        headers={"WWW-Authenticate": "Bearer"},
    )


@router.post(
    "/signup",
    response_model=AuthResponse,
    status_code=status.HTTP_201_CREATED,
)
def signup(
    request: SignupRequest,
    response: Response,
    db: Session = Depends(get_db),
) -> AuthResponse:
    """Create an account and start a refreshable session."""

    validate_auth_settings()
    email = str(request.email).strip().lower()
    existing_user = db.query(User.id).filter(User.email == email).first()
    if existing_user is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    user = User(email=email, password_hash=hash_password(request.password))
    db.add(user)

    try:
        db.flush()
        access_token, refresh_token = _issue_session(db, user)
        db.commit()
        db.refresh(user)
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        ) from exc
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not create the account.",
        ) from exc

    _set_refresh_cookie(response, refresh_token)
    return AuthResponse(
        access_token=access_token,
        user=UserResponse.model_validate(user),
    )


@router.post("/login", response_model=AuthResponse)
def login(
    request: LoginRequest,
    response: Response,
    db: Session = Depends(get_db),
) -> AuthResponse:
    """Verify credentials and start a refreshable session."""

    validate_auth_settings()
    email = str(request.email).strip().lower()
    user = db.query(User).filter(User.email == email).first()
    stored_hash = user.password_hash if user else _DUMMY_PASSWORD_HASH
    if not verify_password(request.password, stored_hash) or user is None:
        raise _authentication_error()

    try:
        access_token, refresh_token = _issue_session(db, user)
        db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not start the session.",
        ) from exc

    _set_refresh_cookie(response, refresh_token)
    return AuthResponse(
        access_token=access_token,
        user=UserResponse.model_validate(user),
    )


@router.post("/refresh", response_model=AuthResponse)
def refresh(
    response: Response,
    refresh_token: str | None = Cookie(
        default=None,
        alias=REFRESH_COOKIE_NAME,
    ),
    db: Session = Depends(get_db),
) -> AuthResponse:
    """Rotate a refresh token and issue a new access token."""

    validate_auth_settings()
    if not refresh_token:
        raise _authentication_error()

    try:
        payload = decode_token(refresh_token, "refresh")
        user_id = int(payload["sub"])
        family_id = str(payload["family_id"])
    except (jwt.PyJWTError, KeyError, TypeError, ValueError) as exc:
        _clear_refresh_cookie(response)
        raise _authentication_error() from exc

    token_hash = hash_refresh_token(refresh_token)
    stored_session = (
        db.query(RefreshSession)
        .filter(RefreshSession.token_hash == token_hash)
        .with_for_update()
        .first()
    )
    if stored_session is None or stored_session.family_id != family_id:
        _clear_refresh_cookie(response)
        raise _authentication_error()

    now = datetime.now(timezone.utc).replace(tzinfo=None)
    if stored_session.revoked_at is not None:
        db.query(RefreshSession).filter(
            RefreshSession.family_id == stored_session.family_id,
            RefreshSession.revoked_at.is_(None),
        ).update(
            {RefreshSession.revoked_at: now},
            synchronize_session=False,
        )
        db.commit()
        _clear_refresh_cookie(response)
        raise _authentication_error()

    if stored_session.expires_at <= now or stored_session.user_id != user_id:
        stored_session.revoked_at = now
        db.commit()
        _clear_refresh_cookie(response)
        raise _authentication_error()

    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        stored_session.revoked_at = now
        db.commit()
        _clear_refresh_cookie(response)
        raise _authentication_error()

    new_refresh_token, new_session = create_refresh_session(
        user.id,
        family_id=stored_session.family_id,
    )
    stored_session.revoked_at = now
    stored_session.replaced_by_token_hash = new_session.token_hash
    db.add(new_session)

    try:
        db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not refresh the session.",
        ) from exc

    _set_refresh_cookie(response, new_refresh_token)
    return AuthResponse(
        access_token=create_access_token(user.id),
        user=UserResponse.model_validate(user),
    )


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    response: Response,
    refresh_token: str | None = Cookie(
        default=None,
        alias=REFRESH_COOKIE_NAME,
    ),
    db: Session = Depends(get_db),
) -> Response:
    """Revoke the refresh-token family and clear the browser cookie."""

    if refresh_token:
        stored_session = (
            db.query(RefreshSession)
            .filter(
                RefreshSession.token_hash == hash_refresh_token(refresh_token)
            )
            .first()
        )
        if stored_session is not None:
            now = datetime.now(timezone.utc).replace(tzinfo=None)
            db.query(RefreshSession).filter(
                RefreshSession.family_id == stored_session.family_id,
                RefreshSession.revoked_at.is_(None),
            ).update(
                {RefreshSession.revoked_at: now},
                synchronize_session=False,
            )
            try:
                db.commit()
            except SQLAlchemyError as exc:
                db.rollback()
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Could not revoke the session.",
                ) from exc

    _clear_refresh_cookie(response)
    response.status_code = status.HTTP_204_NO_CONTENT
    return response


@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)) -> User:
    return current_user
