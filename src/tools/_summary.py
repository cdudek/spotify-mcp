"""Shared helpers for shaping Spotify track payloads down to what Claude needs."""

from __future__ import annotations

from typing import Any


def track_summary(track: dict[str, Any]) -> dict[str, Any]:
    """Trim a Spotify track object to the fields Claude actually uses."""
    return {
        "uri": track["uri"],
        "id": track["id"],
        "name": track["name"],
        "artists": [a["name"] for a in track.get("artists", [])],
        "album": track.get("album", {}).get("name"),
        "duration_ms": track.get("duration_ms"),
        "explicit": track.get("explicit", False),
        "url": track.get("external_urls", {}).get("spotify"),
    }
