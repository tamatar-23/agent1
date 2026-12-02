"""GitHub and Google OAuth 2.0 Authorization Code helpers and CSRF state signing."""

from __future__ import annotations

import hashlib
import hmac
import html
import json
import secrets
import time
from dataclasses import dataclass
from typing import Any, Literal
from urllib.parse import urlencode, urlparse

import httpx

from app.auth.security import _b64url_decode, _b64url_encode
from app.config import get_settings

OAuthProvider = Literal["github", "google"]
OAUTH_STATE_TTL_SECONDS = 600
DEV_CODE_TTL_SECONDS = 300


@dataclass(frozen=True)
class OAuthProfile:
    provider: OAuthProvider
    sub: str
    email: str
    display_name: str
    avatar_url: str | None = None


def sanitize_return_to(return_to: str | None) -> str:
    """Restrict post-login redirect targets to local paths or trusted local origins."""
    if not return_to:
        return "/studio"
    candidate = return_to.strip()
    if candidate.startswith("/") and not candidate.startswith("//") and "\\" not in candidate:
        return candidate
    parsed = urlparse(candidate)
    settings = get_settings()
    allowed_netlocs = {"localhost:5173", "127.0.0.1:5173", "localhost:8000", "127.0.0.1:8000"}
    base_parsed = urlparse(settings.public_base_url)
    if base_parsed.netloc:
        allowed_netlocs.add(base_parsed.netloc)
    if parsed.scheme in ("http", "https") and parsed.netloc in allowed_netlocs:
        path = parsed.path or "/studio"
        query = f"?{parsed.query}" if parsed.query else ""
        return f"{parsed.scheme}://{parsed.netloc}{path}{query}"
    return "/studio"


def _sign_payload(payload: dict[str, Any]) -> str:
    settings = get_settings()
    encoded = _b64url_encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    sig = hmac.new(
        settings.jwt_secret.encode("utf-8"),
        encoded.encode("ascii"),
        hashlib.sha256,
    ).digest()
    return f"{encoded}.{_b64url_encode(sig)}"


def _verify_payload(token: str) -> dict[str, Any] | None:
    try:
        parts = token.split(".")
        if len(parts) != 2:
            return None
        settings = get_settings()
        expected = hmac.new(
            settings.jwt_secret.encode("utf-8"),
            parts[0].encode("ascii"),
            hashlib.sha256,
        ).digest()
        actual = _b64url_decode(parts[1])
        if not hmac.compare_digest(expected, actual):
            return None
        data = json.loads(_b64url_decode(parts[0]).decode("utf-8"))
        if int(data.get("exp", 0)) < int(time.time()):
            return None
        return data
    except Exception:
        return None


def create_oauth_state(
    provider: OAuthProvider,
    guest_token: str | None = None,
    return_to: str | None = None,
) -> str:
    """Create a signed CSRF state token preserving caller guest workspace and return path."""
    now = int(time.time())
    payload = {
        "purpose": "oauth_state",
        "provider": provider,
        "guest_token": (guest_token or "").strip()[:128],
        "return_to": sanitize_return_to(return_to),
        "nonce": secrets.token_urlsafe(12),
        "iat": now,
        "exp": now + OAUTH_STATE_TTL_SECONDS,
    }
    return _sign_payload(payload)


def verify_oauth_state(
    state: str,
    expected_provider: OAuthProvider | None = None,
) -> dict[str, Any] | None:
    """Verify HMAC signature, expiry, and provider match on an OAuth state token."""
    data = _verify_payload(state)
    if not data or data.get("purpose") != "oauth_state":
        return None
    if expected_provider and data.get("provider") != expected_provider:
        return None
    return data


def is_provider_configured(provider: OAuthProvider) -> bool:
    settings = get_settings()
    if provider == "github":
        return bool(settings.github_client_id.strip() and settings.github_client_secret.strip())
    return bool(settings.google_client_id.strip() and settings.google_client_secret.strip())


def build_authorize_url(provider: OAuthProvider, redirect_uri: str, state: str) -> str:
    """Build upstream GitHub or Google OAuth 2.0 authorization URL."""
    settings = get_settings()
    if provider == "github":
        params = {
            "client_id": settings.github_client_id.strip(),
            "redirect_uri": redirect_uri,
            "scope": "read:user user:email",
            "state": state,
        }
        return f"https://github.com/login/oauth/authorize?{urlencode(params)}"

    params = {
        "client_id": settings.google_client_id.strip(),
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "scope": "openid email profile",
        "access_type": "online",
        "prompt": "select_account",
        "state": state,
    }
    return f"https://accounts.google.com/o/oauth2/v2/auth?{urlencode(params)}"


def create_dev_oauth_code(profile: OAuthProfile) -> str:
    """Mint a short-lived signed development authorization code when client IDs are unset."""
    now = int(time.time())
    return _sign_payload(
        {
            "purpose": "dev_oauth_code",
            "provider": profile.provider,
            "sub": profile.sub,
            "email": profile.email,
            "display_name": profile.display_name,
            "avatar_url": profile.avatar_url,
            "exp": now + DEV_CODE_TTL_SECONDS,
        }
    )


def verify_dev_oauth_code(code: str, provider: OAuthProvider) -> OAuthProfile | None:
    """Verify a local development authorization code (disabled outside development)."""
    settings = get_settings()
    if settings.environment != "development" or is_provider_configured(provider):
        return None
    data = _verify_payload(code)
    if not data or data.get("purpose") != "dev_oauth_code" or data.get("provider") != provider:
        return None
    return OAuthProfile(
        provider=provider,
        sub=str(data["sub"]),
        email=str(data["email"]).lower(),
        display_name=str(data["display_name"]),
        avatar_url=data.get("avatar_url"),
    )


async def exchange_github_code(code: str, redirect_uri: str) -> OAuthProfile:
    """Exchange a GitHub OAuth code for a verified primary email and user profile."""
    dev_profile = verify_dev_oauth_code(code, "github")
    if dev_profile is not None:
        return dev_profile

    settings = get_settings()
    async with httpx.AsyncClient(timeout=12.0) as client:
        token_resp = await client.post(
            "https://github.com/login/oauth/access_token",
            headers={"Accept": "application/json"},
            data={
                "client_id": settings.github_client_id.strip(),
                "client_secret": settings.github_client_secret.strip(),
                "code": code,
                "redirect_uri": redirect_uri,
            },
        )
        token_resp.raise_for_status()
        access_token = token_resp.json().get("access_token")
        if not access_token:
            raise ValueError("GitHub did not return an access token.")

        auth_headers = {
            "Authorization": f"Bearer {access_token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        user_resp = await client.get("https://api.github.com/user", headers=auth_headers)
        user_resp.raise_for_status()
        user_data = user_resp.json()

        email = (user_data.get("email") or "").strip().lower()
        if not email:
            emails_resp = await client.get(
                "https://api.github.com/user/emails",
                headers=auth_headers,
            )
            emails_resp.raise_for_status()
            emails = emails_resp.json()
            verified_primary = [
                item["email"]
                for item in emails
                if isinstance(item, dict) and item.get("verified") and item.get("primary")
            ]
            verified_any = [
                item["email"]
                for item in emails
                if isinstance(item, dict) and item.get("verified")
            ]
            chosen = (verified_primary or verified_any or [""])[0]
            email = chosen.strip().lower()

        if not email:
            raise ValueError("GitHub account has no verified email address.")

        display_name = (
            (user_data.get("name") or user_data.get("login") or email.split("@")[0]).strip()
        )
        return OAuthProfile(
            provider="github",
            sub=str(user_data["id"]),
            email=email,
            display_name=display_name[:120],
            avatar_url=user_data.get("avatar_url"),
        )


async def exchange_google_code(code: str, redirect_uri: str) -> OAuthProfile:
    """Exchange a Google OAuth 2.0 code for an OpenID Connect userinfo profile."""
    dev_profile = verify_dev_oauth_code(code, "google")
    if dev_profile is not None:
        return dev_profile

    settings = get_settings()
    async with httpx.AsyncClient(timeout=12.0) as client:
        token_resp = await client.post(
            "https://oauth2.googleapis.com/token",
            data={
                "client_id": settings.google_client_id.strip(),
                "client_secret": settings.google_client_secret.strip(),
                "code": code,
                "grant_type": "authorization_code",
                "redirect_uri": redirect_uri,
            },
        )
        token_resp.raise_for_status()
        access_token = token_resp.json().get("access_token")
        if not access_token:
            raise ValueError("Google did not return an access token.")

        info_resp = await client.get(
            "https://openidconnect.googleapis.com/v1/userinfo",
            headers={"Authorization": f"Bearer {access_token}"},
        )
        info_resp.raise_for_status()
        info = info_resp.json()
        email = (info.get("email") or "").strip().lower()
        if not email or not info.get("email_verified", True):
            raise ValueError("Google account email is missing or unverified.")

        display_name = (info.get("name") or email.split("@")[0]).strip()
        return OAuthProfile(
            provider="google",
            sub=str(info["sub"]),
            email=email,
            display_name=display_name[:120],
            avatar_url=info.get("picture"),
        )


def render_dev_consent_html(
    provider: OAuthProvider,
    callback_path: str,
    state: str,
    dev_code: str,
    profile: OAuthProfile,
) -> str:
    """Render a minimal Matte Carbon local developer OAuth simulator card."""
    title_provider = "GitHub" if provider == "github" else "Google"
    env_key = "GITHUB_CLIENT_ID" if provider == "github" else "GOOGLE_CLIENT_ID"
    approve_href = f"{callback_path}?{urlencode({'code': dev_code, 'state': state})}"
    safe_email = html.escape(profile.email)
    safe_name = html.escape(profile.display_name)
    safe_href = html.escape(approve_href)
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>camelCase Local {title_provider} OAuth Consent</title>
  <style>
    body {{
      margin: 0;
      min-height: 100vh;
      display: grid;
      place-items: center;
      background: #0B0C0E;
      color: #EFECE6;
      font-family: Inter, system-ui, sans-serif;
      padding: 24px;
    }}
    .card {{
      width: 100%;
      max-width: 440px;
      background: #121417;
      border: 1px solid rgba(239, 236, 230, 0.12);
      border-radius: 10px;
      padding: 28px;
    }}
    .eyebrow {{
      font-family: monospace;
      font-size: 11px;
      letter-spacing: 0.08em;
      text-transform: uppercase;
      color: #D4A259;
      margin-bottom: 10px;
    }}
    h1 {{
      font-size: 20px;
      margin: 0 0 10px 0;
      font-weight: 600;
      letter-spacing: -0.02em;
    }}
    p {{
      font-size: 13px;
      line-height: 1.55;
      color: #9A9890;
      margin: 0 0 18px 0;
    }}
    .identity {{
      background: #181B20;
      border: 1px solid rgba(239, 236, 230, 0.08);
      border-radius: 6px;
      padding: 12px 14px;
      margin-bottom: 20px;
      font-size: 13px;
    }}
    .identity strong {{ display: block; color: #EFECE6; margin-bottom: 2px; }}
    .identity span {{ font-family: monospace; font-size: 12px; color: #9A9890; }}
    .actions {{ display: flex; gap: 10px; }}
    a.btn {{
      flex: 1;
      text-align: center;
      text-decoration: none;
      padding: 10px 14px;
      border-radius: 6px;
      font-size: 13px;
      font-weight: 600;
    }}
    a.primary {{ background: #EFECE6; color: #0B0C0E; }}
    a.secondary {{
      border: 1px solid rgba(239, 236, 230, 0.14);
      color: #9A9890;
    }}
    code {{
      font-family: monospace;
      color: #EFECE6;
      font-size: 12px;
    }}
  </style>
</head>
<body>
  <div class="card">
    <div class="eyebrow">Local Development OAuth Sandbox</div>
    <h1>Continue with {title_provider}</h1>
    <p>
      <code>{env_key}</code> is not set in <code>.env</code>, so camelCase opened the local
      development OAuth consent screen. Approving runs the real callback, links your guest
      workspace, and signs an HS256 session token.
    </p>
    <div class="identity">
      <strong>{safe_name}</strong>
      <span>{safe_email} ({title_provider} OAuth 2.0)</span>
    </div>
    <div class="actions">
      <a class="btn primary" id="approve-oauth" href="{safe_href}">Authorize {title_provider} account</a>
      <a class="btn secondary" href="/studio">Cancel</a>
    </div>
  </div>
</body>
</html>"""
