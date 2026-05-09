"""Spotify OAuth: Authorization Code flow + refresh + on-disk token cache."""

from __future__ import annotations

import base64
import http.server
import json
import secrets
import threading
import time
import urllib.parse
import webbrowser
from concurrent.futures import Future
from pathlib import Path
from typing import Any, cast

import httpx

AUTH_URL = "https://accounts.spotify.com/authorize"
TOKEN_URL = "https://accounts.spotify.com/api/token"
REFRESH_LEEWAY_SECONDS = 60
OAUTH_TIMEOUT_SECONDS = 300


class SpotifyAuth:
    """Manages a Spotify access token: cached on disk, auto-refreshed, OAuth on first run."""

    def __init__(
        self,
        client_id: str,
        client_secret: str,
        redirect_uri: str,
        scope: str,
        cache_path: str | Path,
    ) -> None:
        self.client_id = client_id
        self.client_secret = client_secret
        self.redirect_uri = redirect_uri
        self.scope = scope
        self.cache_path = Path(cache_path).expanduser()
        self.cache_path.parent.mkdir(parents=True, exist_ok=True)

    def get_access_token(self) -> str:
        cache = self._load()
        if cache and cache["expires_at"] - REFRESH_LEEWAY_SECONDS > time.time():
            return str(cache["access_token"])
        if cache and cache.get("refresh_token"):
            try:
                return self._refresh(str(cache["refresh_token"]))
            except httpx.HTTPStatusError:
                pass
        return self._authorize()

    def _load(self) -> dict[str, Any] | None:
        if not self.cache_path.exists():
            return None
        try:
            data = cast(dict[str, Any], json.loads(self.cache_path.read_text()))
        except (json.JSONDecodeError, OSError):
            return None
        if "access_token" not in data:
            return None
        # Spotipy-format caches stored absolute timestamp as `expires_at`; if missing, derive it.
        if "expires_at" not in data and "expires_in" in data:
            data["expires_at"] = int(time.time()) + int(data["expires_in"])
        return data

    def _save(self, token: dict[str, Any]) -> None:
        token["expires_at"] = int(time.time()) + int(token["expires_in"])
        self.cache_path.write_text(json.dumps(token, indent=2))

    def _basic_auth_header(self) -> str:
        creds = f"{self.client_id}:{self.client_secret}".encode()
        return f"Basic {base64.b64encode(creds).decode()}"

    def _exchange(self, params: dict[str, str]) -> dict[str, Any]:
        r = httpx.post(
            TOKEN_URL,
            data=params,
            headers={
                "Authorization": self._basic_auth_header(),
                "Content-Type": "application/x-www-form-urlencoded",
            },
            timeout=15.0,
        )
        r.raise_for_status()
        return cast(dict[str, Any], r.json())

    def _refresh(self, refresh_token: str) -> str:
        token = self._exchange({"grant_type": "refresh_token", "refresh_token": refresh_token})
        # Spotify may or may not rotate the refresh_token; preserve the old one if absent.
        token.setdefault("refresh_token", refresh_token)
        token.setdefault("scope", (self._load() or {}).get("scope", self.scope))
        self._save(token)
        return str(token["access_token"])

    def _authorize(self) -> str:
        """Run the browser-based authorization code flow, blocking until complete."""
        state = secrets.token_urlsafe(16)
        params = {
            "client_id": self.client_id,
            "response_type": "code",
            "redirect_uri": self.redirect_uri,
            "scope": self.scope,
            "state": state,
        }
        url = f"{AUTH_URL}?{urllib.parse.urlencode(params)}"
        future, server = self._start_callback_server(state)
        try:
            webbrowser.open(url)
            code = future.result(timeout=OAUTH_TIMEOUT_SECONDS)
        finally:
            server.server_close()

        token = self._exchange(
            {
                "grant_type": "authorization_code",
                "code": code,
                "redirect_uri": self.redirect_uri,
            }
        )
        self._save(token)
        return str(token["access_token"])

    def _start_callback_server(
        self, expected_state: str
    ) -> tuple[Future[str], http.server.HTTPServer]:
        """Spin up a one-shot local HTTP server; return (future-for-code, server-for-cleanup)."""
        parsed = urllib.parse.urlparse(self.redirect_uri)
        host = parsed.hostname or "127.0.0.1"
        port = parsed.port or 80
        future: Future[str] = Future()

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self) -> None:
                qs = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
                if qs.get("state", [""])[0] != expected_state:
                    self.send_error(400, "state mismatch")
                    future.set_exception(RuntimeError("OAuth state mismatch"))
                    return
                if "error" in qs:
                    self.send_error(400, qs["error"][0])
                    future.set_exception(RuntimeError(f"OAuth error: {qs['error'][0]}"))
                    return
                if "code" not in qs:
                    self.send_error(400, "missing code")
                    future.set_exception(RuntimeError("OAuth callback missing code"))
                    return
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.end_headers()
                self.wfile.write(b"<h1>Authorized.</h1><p>You can close this tab.</p>")
                future.set_result(qs["code"][0])

            def log_message(self, *args: Any, **kwargs: Any) -> None:
                pass

        server = http.server.HTTPServer((host, port), Handler)
        threading.Thread(target=server.handle_request, daemon=True).start()
        return future, server
