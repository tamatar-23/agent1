"""Cryptographic password hashing, HS256 JWT tokens, and guest workspace resolution."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import time
from typing import Any

from fastapi import Depends, Header, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.db.models import User, Workspace
from app.db.session import get_db

PBKDF2_ITERATIONS = 600_000


def _b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64url_decode(encoded: str) -> bytes:
    padding = "=" * (-len(encoded) % 4)
    return base64.urlsafe_b64decode((encoded + padding).encode("ascii"))


def hash_token(token: str) -> str:
    """Hash a guest workspace token with SHA-256 so raw tokens are not stored in plaintext."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def hash_password(password: str) -> str:
    """Hash user password using PBKDF2-HMAC-SHA256 with 600k iterations."""
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS)
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${_b64url_encode(salt)}${_b64url_encode(digest)}"


def verify_password(password: str, stored_hash: str | None) -> bool:
    """Constant-time verification of PBKDF2 password hash."""
    if not stored_hash:
        return False
    try:
        scheme, iter_str, salt_b64, digest_b64 = stored_hash.split("$", 3)
        if scheme != "pbkdf2_sha256":
            return False
        iterations = int(iter_str)
        salt = _b64url_decode(salt_b64)
        expected = _b64url_decode(digest_b64)
        candidate = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
        return hmac.compare_digest(candidate, expected)
    except Exception:
        return False


def create_jwt(user_id: str, email: str) -> str:
    """Mint a compact signed HS256 JWT without third-party C dependencies."""
    settings = get_settings()
    now = int(time.time())
    header = {"alg": "HS256", "typ": "JWT"}
    payload = {
        "sub": user_id,
        "email": email,
        "iat": now,
        "exp": now + settings.jwt_expire_hours * 3600,
    }
    signing_input = (
        f"{_b64url_encode(json.dumps(header, separators=(',', ':')).encode())}."
        f"{_b64url_encode(json.dumps(payload, separators=(',', ':')).encode())}"
    )
    signature = hmac.new(
        settings.jwt_secret.encode("utf-8"),
        signing_input.encode("ascii"),
        hashlib.sha256,
    ).digest()
    return f"{signing_input}.{_b64url_encode(signature)}"


def decode_jwt(token: str) -> dict[str, Any] | None:
    """Verify HS256 signature and expiration, returning payload or None."""
    try:
        parts = token.split(".")
        if len(parts) != 3:
            return None
        signing_input = f"{parts[0]}.{parts[1]}"
        settings = get_settings()
        expected_sig = hmac.new(
            settings.jwt_secret.encode("utf-8"),
            signing_input.encode("ascii"),
            hashlib.sha256,
        ).digest()
        actual_sig = _b64url_decode(parts[2])
        if not hmac.compare_digest(expected_sig, actual_sig):
            return None
        payload = json.loads(_b64url_decode(parts[1]).decode("utf-8"))
        if int(payload.get("exp", 0)) < int(time.time()):
            return None
        return payload
    except Exception:
        return None


async def resolve_workspace(
    db: AsyncSession = Depends(get_db),
    authorization: str | None = Header(default=None),
    x_workspace_token: str | None = Header(default=None),
) -> tuple[Workspace, User | None, str | None]:
    """Resolve active Workspace from Bearer JWT or X-Workspace-Token, creating guest state if needed.

    Returns (workspace, optional_user, newly_minted_guest_token).
    """
    user: User | None = None
    if authorization and authorization.lower().startswith("bearer "):
        jwt_token = authorization.split(" ", 1)[1].strip()
        claims = decode_jwt(jwt_token)
        if claims and claims.get("sub"):
            res = await db.execute(select(User).where(User.id == claims["sub"]))
            user = res.scalar_one_or_none()
            if user is None:
                raise HTTPException(status_code=401, detail="Invalid user session")
            ws_res = await db.execute(
                select(Workspace)
                .where(Workspace.user_id == user.id)
                .order_by(Workspace.updated_at.desc())
            )
            ws = ws_res.scalars().first()
            if ws is not None:
                return ws, user, None

    if x_workspace_token and len(x_workspace_token.strip()) >= 16:
        token_hash = hash_token(x_workspace_token.strip())
        ws_res = await db.execute(
            select(Workspace).where(Workspace.guest_token_hash == token_hash)
        )
        ws = ws_res.scalar_one_or_none()
        if ws is not None:
            if user is not None and ws.user_id is None:
                ws.user_id = user.id
                await db.commit()
            return ws, user, None

    minted_token = secrets.token_urlsafe(24)
    ws = Workspace(
        user_id=user.id if user else None,
        guest_token_hash=hash_token(minted_token),
        active_problem_slug="two-sum",
        preferences_json={"theme": "carbon"},
    )
    db.add(ws)
    await db.commit()
    await db.refresh(ws)
    return ws, user, minted_token
