"""Importing this package registers every @mcp.tool function on the server."""

from __future__ import annotations

from tools import playlists, search, user

__all__ = ["playlists", "search", "user"]
