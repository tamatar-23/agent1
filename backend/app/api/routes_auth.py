"""Guest workspace provisioning, PBKDF2/HS256 JWT auth, and GitHub/Google OAuth 2.0 routes."""

from __future__ import annotations

from urllib.parse import urlencode

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from pydantic import BaseModel, Field
from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.oauth import (
    OAuthProfile,
    OAuthProvider,
    build_authorize_url,
    create_dev_oauth_code,
    create_oauth_state,
    exchange_github_code,
    exchange_google_code,
    is_provider_configured,
    render_dev_consent_html,
    sanitize_return_to,
    verify_oauth_state,
)
from app.auth.security import (
    create_jwt,
    hash_password,
    hash_token,
    resolve_workspace,
    verify_password,
)
from app.config import get_settings
from app.db.models import User, Workspace
from app.db.session import get_db

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _serialize_user(user: User) -> dict:
    return {
        "id": user.id,
        "email": user.email,
        "display_name": user.display_name,
        "oauth_provider": user.oauth_provider,
        "avatar_url": user.avatar_url,
    }


def _parse_provider(raw: str) -> OAuthProvider:
    norm = raw.strip().lower()
    if norm not in ("github", "google"):
        raise HTTPException(status_code=404, detail=f"Unsupported OAuth provider '{raw}'.")
    return norm  # type: ignore[return-value]


def _callback_url_for(request: Request, provider: OAuthProvider) -> str:
    return str(request.url_for("oauth_callback", provider=provider))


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


@router.get("/providers")
async def list_auth_providers() -> dict:
    """Return GitHub and Google OAuth availability plus local dev sandbox status."""
    settings = get_settings()
    is_dev = settings.environment == "development"
    gh_ready = is_provider_configured("github")
    gg_ready = is_provider_configured("google")
    return {
        "jwt_enabled": True,
        "github": {
            "enabled": gh_ready or is_dev,
            "configured": gh_ready,
            "dev_sandbox": (not gh_ready) and is_dev,
        },
        "google": {
            "enabled": gg_ready or is_dev,
            "configured": gg_ready,
            "dev_sandbox": (not gg_ready) and is_dev,
        },
    }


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
        user=_serialize_user(user) if user else None,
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
        user=_serialize_user(user),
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
    if user is None:
        raise HTTPException(status_code=401, detail="Incorrect email or password.")
    if user.password_hash is None:
        provider_label = (user.oauth_provider or "OAuth").capitalize()
        raise HTTPException(
            status_code=401,
            detail=f"This account signs in with {provider_label}. Use Continue with {provider_label}.",
        )
    if not verify_password(payload.password, user.password_hash):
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
        user=_serialize_user(user),
    )


@router.get("/oauth/{provider}/authorize")
async def oauth_authorize(
    provider: str,
    request: Request,
    guest_token: str | None = Query(default=None),
    return_to: str | None = Query(default="/studio"),
) -> RedirectResponse:
    """Start GitHub or Google OAuth 2.0 Authorization Code flow."""
    prov = _parse_provider(provider)
    state = create_oauth_state(prov, guest_token=guest_token, return_to=return_to)
    redirect_uri = _callback_url_for(request, prov)

    if is_provider_configured(prov):
        upstream_url = build_authorize_url(prov, redirect_uri=redirect_uri, state=state)
        return RedirectResponse(url=upstream_url, status_code=302)

    settings = get_settings()
    if settings.environment == "development":
        consent_path = str(request.url_for("oauth_dev_consent", provider=prov))
        return RedirectResponse(
            url=f"{consent_path}?{urlencode({'state': state})}",
            status_code=302,
        )

    raise HTTPException(
        status_code=503,
        detail=f"{prov.capitalize()} OAuth client credentials are not configured on this server.",
    )


@router.get("/oauth/{provider}/dev-consent", response_class=HTMLResponse, name="oauth_dev_consent")
async def oauth_dev_consent(
    provider: str,
    request: Request,
    state: str = Query(...),
) -> HTMLResponse:
    """Local development OAuth consent card used only when cloud client IDs are unset."""
    prov = _parse_provider(provider)
    settings = get_settings()
    if settings.environment != "development" or is_provider_configured(prov):
        raise HTTPException(status_code=404, detail="Development OAuth sandbox is disabled.")

    claims = verify_oauth_state(state, expected_provider=prov)
    if claims is None:
        raise HTTPException(status_code=400, detail="Invalid or expired OAuth state.")

    profile = (
        OAuthProfile(
            provider="github",
            sub="dev-github-1001",
            email="github.dev@camelcase.local",
            display_name="Ada Lovelace (GitHub)",
            avatar_url=None,
        )
        if prov == "github"
        else OAuthProfile(
            provider="google",
            sub="dev-google-2002",
            email="google.dev@camelcase.local",
            display_name="Edsger Dijkstra (Google)",
            avatar_url=None,
        )
    )
    dev_code = create_dev_oauth_code(profile)
    callback_path = request.url_for("oauth_callback", provider=prov).path
    html_doc = render_dev_consent_html(
        provider=prov,
        callback_path=callback_path,
        state=state,
        dev_code=dev_code,
        profile=profile,
    )
    return HTMLResponse(content=html_doc, status_code=200)


@router.get("/oauth/{provider}/callback", name="oauth_callback")
async def oauth_callback(
    provider: str,
    request: Request,
    code: str | None = Query(default=None),
    state: str | None = Query(default=None),
    error: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
) -> RedirectResponse:
    """Complete OAuth 2.0 code exchange, claim guest workspace, and issue signed HS256 JWT."""
    prov = _parse_provider(provider)
    if error:
        return RedirectResponse(url="/studio#oauth_error=access_denied", status_code=302)
    if not code or not state:
        raise HTTPException(status_code=400, detail="Missing OAuth authorization code or state.")

    claims = verify_oauth_state(state, expected_provider=prov)
    if claims is None:
        raise HTTPException(status_code=400, detail="Invalid or expired OAuth state parameter.")

    redirect_uri = _callback_url_for(request, prov)
    try:
        if prov == "github":
            profile = await exchange_github_code(code, redirect_uri=redirect_uri)
        else:
            profile = await exchange_google_code(code, redirect_uri=redirect_uri)
    except Exception as exc:
        raise HTTPException(
            status_code=400,
            detail=f"Failed to verify {prov.capitalize()} authorization code: {exc}",
        ) from exc

    res = await db.execute(
        select(User).where(
            and_(User.oauth_provider == profile.provider, User.oauth_sub == profile.sub)
        )
    )
    user = res.scalar_one_or_none()
    if user is None:
        email_res = await db.execute(select(User).where(User.email == profile.email))
        user = email_res.scalar_one_or_none()
        if user is None:
            user = User(
                email=profile.email,
                display_name=profile.display_name,
                password_hash=None,
                oauth_provider=profile.provider,
                oauth_sub=profile.sub,
                avatar_url=profile.avatar_url,
            )
            db.add(user)
            await db.flush()
        else:
            user.oauth_provider = user.oauth_provider or profile.provider
            user.oauth_sub = user.oauth_sub or profile.sub
            if profile.avatar_url:
                user.avatar_url = profile.avatar_url
    else:
        user.display_name = profile.display_name or user.display_name
        if profile.avatar_url:
            user.avatar_url = profile.avatar_url

    owned_ws_res = await db.execute(
        select(Workspace)
        .where(Workspace.user_id == user.id)
        .order_by(Workspace.updated_at.desc())
    )
    owned_ws = owned_ws_res.scalars().first()

    guest_token = (claims.get("guest_token") or "").strip()
    guest_ws: Workspace | None = None
    if len(guest_token) >= 16:
        guest_res = await db.execute(
            select(Workspace).where(Workspace.guest_token_hash == hash_token(guest_token))
        )
        guest_ws = guest_res.scalar_one_or_none()

    if owned_ws is None and guest_ws is not None and guest_ws.user_id is None:
        guest_ws.user_id = user.id
    elif owned_ws is not None and guest_ws is not None and guest_ws.id != owned_ws.id:
        guest_completed = list((guest_ws.preferences_json or {}).get("completed_lessons", []))
        if guest_completed:
            prefs = dict(owned_ws.preferences_json or {})
            merged = list(dict.fromkeys([*prefs.get("completed_lessons", []), *guest_completed]))
            prefs["completed_lessons"] = merged
            owned_ws.preferences_json = prefs

    await db.commit()
    await db.refresh(user)

    jwt_token = create_jwt(user.id, user.email)
    return_to = sanitize_return_to(claims.get("return_to"))
    return RedirectResponse(url=f"{return_to}#oauth_token={jwt_token}", status_code=302)
