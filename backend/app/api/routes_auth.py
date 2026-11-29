"""Guest workspace provisioning and optional JWT registration/login endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.security import (
    create_jwt,
    hash_password,
    resolve_workspace,
    verify_password,
)
from app.db.models import User, Workspace
from app.db.session import get_db

router = APIRouter(prefix="/api/auth", tags=["auth"])


class SessionResponse(BaseModel):
    workspace_id: str
    active_problem_slug: str
    preferences: dict
    guest_token: str | None = None
    user: dict | None = None


class RegisterRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=255)
    display_name: str = Field(..., min_length=1, max_length=120)
    password: str = Field(..., min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=255)
    password: str = Field(..., min_length=8, max_length=128)


class AuthTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    workspace_id: str
    user: dict


@router.post("/session", response_model=SessionResponse)
async def init_or_restore_session(
    resolved: tuple[Workspace, User | None, str | None] = Depends(resolve_workspace),
) -> SessionResponse:
    """Provision an instant guest workspace or restore an existing JWT/guest workspace."""
    ws, user, minted_guest_token = resolved
    return SessionResponse(
        workspace_id=ws.id,
        active_problem_slug=ws.active_problem_slug,
        preferences=ws.preferences_json or {},
        guest_token=minted_guest_token,
        user={"id": user.id, "email": user.email, "display_name": user.display_name}
        if user
        else None,
    )


@router.post("/register", response_model=AuthTokenResponse)
async def register_account(
    payload: RegisterRequest,
    db: AsyncSession = Depends(get_db),
    resolved: tuple[Workspace, User | None, str | None] = Depends(resolve_workspace),
) -> AuthTokenResponse:
    """Create a user account and attach the caller's active guest workspace so zero work is lost."""
    email_norm = payload.email.strip().lower()
    if "@" not in email_norm or "." not in email_norm.split("@")[-1]:
        raise HTTPException(status_code=400, detail="Enter a valid email address.")

    existing = await db.execute(select(User).where(User.email == email_norm))
    if existing.scalar_one_or_none() is not None:
        raise HTTPException(status_code=409, detail="An account with this email already exists.")

    ws, _, _ = resolved
    user = User(
        email=email_norm,
        display_name=payload.display_name.strip(),
        password_hash=hash_password(payload.password),
    )
    db.add(user)
    await db.flush()

    if ws.user_id is None:
        ws.user_id = user.id

    await db.commit()
    await db.refresh(user)
    token = create_jwt(user.id, user.email)
    return AuthTokenResponse(
        access_token=token,
        workspace_id=ws.id,
        user={"id": user.id, "email": user.email, "display_name": user.display_name},
    )


@router.post("/login", response_model=AuthTokenResponse)
async def login_account(
    payload: LoginRequest,
    db: AsyncSession = Depends(get_db),
    resolved: tuple[Workspace, User | None, str | None] = Depends(resolve_workspace),
) -> AuthTokenResponse:
    """Authenticate an existing account and return a signed JWT plus synced workspace."""
    email_norm = payload.email.strip().lower()
    res = await db.execute(select(User).where(User.email == email_norm))
    user = res.scalar_one_or_none()
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Incorrect email or password.")

    caller_ws, _, _ = resolved
    ws_res = await db.execute(
        select(Workspace)
        .where(Workspace.user_id == user.id)
        .order_by(Workspace.updated_at.desc())
    )
    owned_ws = ws_res.scalars().first()
    if owned_ws is None:
        caller_ws.user_id = user.id
        await db.commit()
        target_ws = caller_ws
    else:
        target_ws = owned_ws

    token = create_jwt(user.id, user.email)
    return AuthTokenResponse(
        access_token=token,
        workspace_id=target_ws.id,
        user={"id": user.id, "email": user.email, "display_name": user.display_name},
    )
