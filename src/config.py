"""Centralized settings loaded from environment / .env."""

from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    spotify_client_id: str
    spotify_client_secret: str
    spotify_redirect_uri: str
    spotify_cache_path: str
    mcp_host: str
    mcp_port: int
    mcp_path: str


def _require(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(
            f"{name} must be set in .env (see https://developer.spotify.com/dashboard)"
        )
    return value


settings = Settings(
    spotify_client_id=_require("SPOTIFY_CLIENT_ID"),
    spotify_client_secret=_require("SPOTIFY_CLIENT_SECRET"),
    spotify_redirect_uri=os.getenv("SPOTIFY_REDIRECT_URI", "http://127.0.0.1:8080/callback"),
    spotify_cache_path=os.getenv(
        "SPOTIFY_CACHE_PATH",
        os.getenv("SPOTIPY_CACHE_PATH", "~/.spotify-mcp-cache"),
    ),
    mcp_host=os.getenv("MCP_HOST", "127.0.0.1"),
    mcp_port=int(os.getenv("MCP_PORT", "8765")),
    mcp_path=os.getenv("MCP_PATH", "/mcp"),
)
