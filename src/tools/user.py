"""User / library MCP tools."""

from __future__ import annotations

from typing import Any

from clients import spotify
from server import mcp


@mcp.tool
def whoami() -> dict[str, Any]:
    """Return the current authenticated Spotify user."""
    me = spotify().get("me")
    return {
        "id": me["id"],
        "display_name": me.get("display_name"),
        "email": me.get("email"),
        "country": me.get("country"),
        "product": me.get("product"),
    }
