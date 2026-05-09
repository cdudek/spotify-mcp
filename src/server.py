"""FastMCP server bootstrap. Tool definitions live under tools/."""

from __future__ import annotations

from fastmcp import FastMCP

from config import settings

mcp = FastMCP(
    name="spotify-personal",
    instructions=(
        "Personal Spotify control. Use search_tracks to resolve track names "
        "to URIs, then create_playlist + add_tracks_to_playlist (which "
        "automatically batches in chunks of 100). After bulk-adding tracks, "
        "always call get_playlist to verify the count matches what was "
        "requested. Search returns the top match by default; if a result "
        "looks wrong, search again with the artist included."
    ),
)


def run() -> None:
    """Start the MCP server over streamable HTTP."""
    import tools  # noqa: F401  — importing registers @mcp.tool functions

    mcp.run(
        transport="http",
        host=settings.mcp_host,
        port=settings.mcp_port,
        path=settings.mcp_path,
    )
