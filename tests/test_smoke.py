"""Smoke tests: imports resolve, MCP tools register, and key contracts hold.

These tests do not hit the network — they verify structure only.
"""

from __future__ import annotations

import asyncio


def test_settings_load() -> None:
    from config import settings

    assert settings.spotify_client_id == "test-client-id"
    assert settings.mcp_path == "/mcp"


def test_server_and_tools_register() -> None:
    """Importing the tools package must register all 10 @mcp.tool functions."""
    import tools  # noqa: F401  — triggers registration
    from server import mcp

    registered = asyncio.run(mcp._list_tools())
    names = {t.name for t in registered}
    expected = {
        "search_tracks",
        "search_tracks_batch",
        "create_playlist",
        "add_tracks_to_playlist",
        "get_playlist",
        "list_my_playlists",
        "remove_tracks_from_playlist",
        "reorder_playlist",
        "update_playlist_details",
        "whoami",
    }
    assert expected <= names, f"missing tools: {expected - names}"
    assert mcp.name == "spotify-personal"
