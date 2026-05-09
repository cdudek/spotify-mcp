"""SpotifyClient tests — exercise the request shape against a mocked transport."""

from __future__ import annotations

import json
from typing import Any

import httpx
import pytest

from clients.spotify import SpotifyClient


class _StubAuth:
    def get_access_token(self) -> str:
        return "test-token"


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> SpotifyClient:
    """SpotifyClient wired to a MockTransport so requests stay in-process."""
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        if request.method == "POST" and request.url.path.endswith("/me/playlists"):
            return httpx.Response(201, json={"id": "abc", "uri": "spotify:playlist:abc"})
        if request.method == "GET" and request.url.path.endswith("/items"):
            return httpx.Response(200, json={"items": [{"item": {"uri": "x"}}], "next": None})
        if request.method == "DELETE":
            return httpx.Response(204)
        return httpx.Response(200, json={"ok": True})

    sp = SpotifyClient.__new__(SpotifyClient)
    sp._auth = _StubAuth()  # type: ignore[assignment]
    sp._http = httpx.Client(transport=httpx.MockTransport(handler))
    sp._captured = requests  # type: ignore[attr-defined]  — for assertions
    return sp


def _captured(client: SpotifyClient) -> list[httpx.Request]:
    return client._captured  # type: ignore[attr-defined]


def test_get_attaches_bearer_and_resolves_path(client: SpotifyClient) -> None:
    client.get("me")
    req = _captured(client)[0]
    assert req.method == "GET"
    assert str(req.url) == "https://api.spotify.com/v1/me"
    assert req.headers["Authorization"] == "Bearer test-token"


def test_post_sends_json_body(client: SpotifyClient) -> None:
    client.post("me/playlists", json={"name": "x"})
    req = _captured(client)[0]
    assert req.method == "POST"
    assert json.loads(req.content) == {"name": "x"}


def test_204_returns_none(client: SpotifyClient) -> None:
    assert client.delete("playlists/x/followers") is None


def test_paginate_walks_next_chain() -> None:
    pages = [
        {
            "items": [{"item": {"id": 1}}],
            "next": "https://api.spotify.com/v1/playlists/x/items?offset=1",
        },
        {"items": [{"item": {"id": 2}}], "next": None},
    ]
    seen_urls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen_urls.append(str(request.url))
        return httpx.Response(200, json=pages.pop(0))

    sp = SpotifyClient.__new__(SpotifyClient)
    sp._auth = _StubAuth()  # type: ignore[assignment]
    sp._http = httpx.Client(transport=httpx.MockTransport(handler))

    items = list(sp.paginate("playlists/x/items"))
    assert items == [{"item": {"id": 1}}, {"item": {"id": 2}}]
    assert len(seen_urls) == 2


def test_error_message_includes_spotify_detail() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(403, json={"error": {"status": 403, "message": "Forbidden"}})

    sp = SpotifyClient.__new__(SpotifyClient)
    sp._auth = _StubAuth()  # type: ignore[assignment]
    sp._http = httpx.Client(transport=httpx.MockTransport(handler))

    with pytest.raises(httpx.HTTPStatusError) as exc:
        sp.get("nonexistent")
    assert "403" in str(exc.value)
    assert "Forbidden" in str(exc.value)


def test_track_summary_extracts_expected_fields() -> None:
    from tools._summary import track_summary

    track: dict[str, Any] = {
        "uri": "spotify:track:1",
        "id": "1",
        "name": "Test",
        "artists": [{"name": "A"}, {"name": "B"}],
        "album": {"name": "Album"},
        "duration_ms": 200000,
        "explicit": True,
        "external_urls": {"spotify": "https://open.spotify.com/track/1"},
    }
    assert track_summary(track) == {
        "uri": "spotify:track:1",
        "id": "1",
        "name": "Test",
        "artists": ["A", "B"],
        "album": "Album",
        "duration_ms": 200000,
        "explicit": True,
        "url": "https://open.spotify.com/track/1",
    }
