"""Search-related MCP tools."""

from __future__ import annotations

from typing import Any

from clients import spotify
from server import mcp
from tools._summary import track_summary


@mcp.tool
def search_tracks(query: str, limit: int = 5) -> list[dict[str, Any]]:
    """Search Spotify for tracks. Returns up to `limit` matches with URIs.

    Tips:
    - Include the artist name for accuracy ("Spiritual Basslines Frits Wentink"
      not just "Spiritual Basslines").
    - Add the remix name to pick a specific version.
    """
    results = spotify().get("search", q=query, type="track", limit=min(limit, 20))
    items = results.get("tracks", {}).get("items", [])
    return [track_summary(t) for t in items]


@mcp.tool
def search_tracks_batch(queries: list[str]) -> list[dict[str, Any]]:
    """Search for multiple tracks in one call. Returns the top match per query."""
    sp = spotify()
    out: list[dict[str, Any]] = []
    for q in queries:
        results = sp.get("search", q=q, type="track", limit=1)
        items = results.get("tracks", {}).get("items", [])
        if items:
            summary = track_summary(items[0])
            summary["query"] = q
            out.append(summary)
        else:
            out.append({"query": q, "uri": None, "error": "no match"})
    return out
