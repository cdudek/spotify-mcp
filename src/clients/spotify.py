"""Spotify Web API client. httpx + bearer-token auth."""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

import httpx

from clients.auth import SpotifyAuth
from config import settings

API_BASE = "https://api.spotify.com/v1"

SCOPES = " ".join(
    [
        "playlist-read-private",
        "playlist-read-collaborative",
        "playlist-modify-private",
        "playlist-modify-public",
        "user-library-read",
        "user-library-modify",
        "user-read-private",
        "user-read-email",
        "user-top-read",
        "user-read-recently-played",
    ]
)


class SpotifyClient:
    """httpx-based Spotify Web API client."""

    def __init__(self) -> None:
        self._auth = SpotifyAuth(
            client_id=settings.spotify_client_id,
            client_secret=settings.spotify_client_secret,
            redirect_uri=settings.spotify_redirect_uri,
            scope=SCOPES,
            cache_path=settings.spotify_cache_path,
        )
        self._http = httpx.Client(timeout=15.0)

    def _request(self, method: str, path: str, **kwargs: Any) -> Any:
        url = path if path.startswith("http") else f"{API_BASE}/{path.lstrip('/')}"
        kwargs.setdefault("headers", {})["Authorization"] = (
            f"Bearer {self._auth.get_access_token()}"
        )
        r = self._http.request(method, url, **kwargs)
        if r.status_code >= 400:
            try:
                detail = r.json().get("error", {}).get("message", r.text)
            except (ValueError, AttributeError):
                detail = r.text
            raise httpx.HTTPStatusError(
                f"{method} {url} -> {r.status_code}: {detail}",
                request=r.request,
                response=r,
            )
        if r.status_code == 204 or not r.content:
            return None
        return r.json()

    def get(self, path: str, **params: Any) -> Any:
        return self._request("GET", path, params=params or None)

    def post(self, path: str, json: Any = None) -> Any:
        return self._request("POST", path, json=json)

    def put(self, path: str, json: Any = None) -> Any:
        return self._request("PUT", path, json=json)

    def delete(self, path: str, json: Any = None) -> Any:
        return self._request("DELETE", path, json=json)

    def paginate(self, path: str, **params: Any) -> Iterator[dict[str, Any]]:
        """Yield items across paginated endpoints by following `next` URLs."""
        page = self.get(path, **params)
        while page:
            yield from page.get("items", [])
            nxt = page.get("next")
            if not nxt:
                return
            page = self._request("GET", nxt)


def chunked(items: list[Any], size: int) -> list[list[Any]]:
    """Split a list into chunks of `size`."""
    return [items[i : i + size] for i in range(0, len(items), size)]
