"""Lazy singleton accessor for the SpotifyClient — constructed on first use."""

from __future__ import annotations

from clients.spotify import SpotifyClient

_client: SpotifyClient | None = None


def spotify() -> SpotifyClient:
    """Return the process-wide SpotifyClient, lazy-constructing it on first call."""
    global _client
    if _client is None:
        _client = SpotifyClient()
    return _client


__all__ = ["SpotifyClient", "spotify"]
