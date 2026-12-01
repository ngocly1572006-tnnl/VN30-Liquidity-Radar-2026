"""Read-only SSI FastConnect V3 authentication.

Place at src/ssi_api/auth.py. Secrets are loaded from .env and never printed.
"""
from __future__ import annotations

import os
import time
from datetime import datetime, timezone
from typing import Any

import requests
from dotenv import load_dotenv

load_dotenv()
TOKEN_URL = "https://api.ssi.com.vn/api/v3/auth/token"


class SSIAuthError(RuntimeError):
    """An authentication error safe to display without exposing secrets."""


class SSIAuthenticator:
    def __init__(self, api_key: str | None = None, api_secret: str | None = None,
                 session: requests.Session | None = None, timeout: float = 15):
        self._key = api_key if api_key is not None else os.getenv("SSI_API_KEY", "")
        self._secret = api_secret if api_secret is not None else os.getenv("SSI_API_SECRET", "")
        self._session = session if session is not None else requests.Session()
        self._timeout = timeout
        self._token: str | None = None
        self._expires_monotonic = 0.0

    def get_access_token(self, force_refresh: bool = False) -> str:
        if not force_refresh and self._token and time.monotonic() < self._expires_monotonic - 60:
            return self._token
        if not self._key.strip() or not self._secret.strip():
            raise SSIAuthError("Missing SSI_API_KEY or SSI_API_SECRET in .env")
        try:
            response = self._session.post(
                TOKEN_URL,
                json={"apiKey": self._key, "apiSecret": self._secret},
                headers={"Content-Type": "application/json"},
                timeout=self._timeout,
                allow_redirects=False,
            )
        except requests.RequestException:
            raise SSIAuthError("Cannot reach SSI authentication service") from None
        if response.status_code != 200:
            raise SSIAuthError(f"SSI token request failed (HTTP {response.status_code})")
        try:
            body: Any = response.json()
            if not isinstance(body, dict):
                raise ValueError("not a JSON object")
            token = body.get("accessToken")
            expires_at = body.get("expiresAt")
            if not isinstance(token, str) or not token.strip():
                raise ValueError("missing accessToken")
            if not isinstance(expires_at, (int, float)):
                raise ValueError("missing expiresAt")
            # SSI docs show epoch milliseconds; accept seconds too.
            expiry_seconds = float(expires_at) / (1000 if expires_at > 1e11 else 1)
            remaining = expiry_seconds - datetime.now(timezone.utc).timestamp()
            if remaining <= 60:
                raise ValueError("token already expired")
        except (ValueError, TypeError):
            raise SSIAuthError("Unexpected SSI token response; verify API key permissions") from None
        self._token = token
        self._expires_monotonic = time.monotonic() + remaining
        return token

    def authorization_headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.get_access_token()}"}

    def invalidate(self) -> None:
        self._token = None
        self._expires_monotonic = 0.0
