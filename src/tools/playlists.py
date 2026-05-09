"""Playlist mutation + retrieval tools.

Spotify silently restructured several playlist endpoints in early 2026:
- Creation moved from POST /users/{id}/playlists to POST /me/playlists.
- Item operations moved from /playlists/{id}/tracks to /playlists/{id}/items,
  and DELETE now requires {positions, snapshot_id} instead of URIs.
- The playlist response no longer wraps tracks in a {tracks: {items, total}}
  envelope; items are top-level, total only appears on the dedicated
  /playlists/{id}/items endpoint, and the per-item wrapper key was renamed
  from `track` to `item`.

The implementations below target the post-migration shape and tolerate the
legacy wrapper key on the off chance it comes back.
"""

from __future__ import annotations

from typing import Any

from clients import spotify
from clients.spotify import chunked
from server import mcp
from tools._summary import track_summary


@mcp.tool
def create_playlist(
    name: str,
    description: str = "",
    public: bool = False,
) -> dict[str, Any]:
    """Create a new (empty) playlist on the current user's account."""
    sp = spotify()
    me = sp.get("me")
    pl = sp.post(
        "me/playlists",
        json={"name": name, "public": public, "description": description},
    )
    return {
        "id": pl["id"],
        "uri": pl["uri"],
        "name": pl["name"],
        "url": pl["external_urls"]["spotify"],
        "owner": me["id"],
    }


@mcp.tool
def add_tracks_to_playlist(
    playlist_id: str,
    track_uris: list[str],
    position: int | None = None,
) -> dict[str, Any]:
    """Add tracks to a playlist. Auto-batches into chunks of 100 (Spotify's hard limit)."""
    sp = spotify()
    added = 0
    for batch in chunked(track_uris, 100):
        body: dict[str, Any] = {"uris": batch}
        if position is not None:
            body["position"] = position + added
        sp.post(f"playlists/{playlist_id}/items", json=body)
        added += len(batch)

    pl = sp.get(f"playlists/{playlist_id}")
    items_envelope = sp.get(f"playlists/{playlist_id}/items", limit=1)
    return {
        "added": added,
        "playlist_total": items_envelope["total"],
        "playlist_name": pl["name"],
    }


@mcp.tool
def get_playlist(playlist_id: str) -> dict[str, Any]:
    """Get playlist details + full track list. Paginates automatically."""
    sp = spotify()
    pl = sp.get(f"playlists/{playlist_id}")
    tracks = [
        track_summary(track)
        for entry in sp.paginate(f"playlists/{playlist_id}/items")
        if (track := entry.get("item") or entry.get("track"))
    ]
    return {
        "id": pl["id"],
        "name": pl["name"],
        "description": pl.get("description"),
        "url": pl["external_urls"]["spotify"],
        "total": len(tracks),
        "tracks": tracks,
    }


@mcp.tool
def list_my_playlists(limit: int = 50) -> list[dict[str, Any]]:
    """List the current user's playlists (most recent first)."""
    results = spotify().get("me/playlists", limit=min(limit, 50))
    return [
        {
            "id": p["id"],
            "name": p["name"],
            "url": p["external_urls"]["spotify"],
            "owner": p["owner"]["display_name"],
        }
        for p in results["items"]
    ]


@mcp.tool
def remove_tracks_from_playlist(
    playlist_id: str,
    track_uris: list[str],
) -> dict[str, Any]:
    """Remove all occurrences of the given tracks from a playlist."""
    sp = spotify()
    targets = set(track_uris)
    snapshot_id = sp.get(f"playlists/{playlist_id}", fields="snapshot_id")["snapshot_id"]

    positions = [
        idx
        for idx, entry in enumerate(sp.paginate(f"playlists/{playlist_id}/items"))
        if (entry.get("item") or entry.get("track") or {}).get("uri") in targets
    ]

    for batch in chunked(positions, 100):
        result = sp.delete(
            f"playlists/{playlist_id}/items",
            json={"positions": batch, "snapshot_id": snapshot_id},
        )
        snapshot_id = result["snapshot_id"]
    return {"removed": len(positions)}


@mcp.tool
def reorder_playlist(
    playlist_id: str,
    range_start: int,
    insert_before: int,
    range_length: int = 1,
) -> dict[str, str]:
    """Reorder a contiguous range of tracks within a playlist.

    range_start: index of the first track to move (0-based).
    insert_before: index to drop the moved tracks before.
    range_length: how many consecutive tracks to move.
    """
    spotify().put(
        f"playlists/{playlist_id}/items",
        json={
            "range_start": range_start,
            "insert_before": insert_before,
            "range_length": range_length,
        },
    )
    return {"status": "reordered"}


@mcp.tool
def update_playlist_details(
    playlist_id: str,
    name: str | None = None,
    description: str | None = None,
    public: bool | None = None,
) -> dict[str, str]:
    """Update playlist name, description, or visibility."""
    body: dict[str, Any] = {}
    if name is not None:
        body["name"] = name
    if description is not None:
        body["description"] = description
    if public is not None:
        body["public"] = public
    spotify().put(f"playlists/{playlist_id}", json=body)
    return {"status": "updated"}
