"""Test config: stub credentials so settings/import code works without a real .env."""

from __future__ import annotations

import os

# Set before any project module is imported. Pytest collects conftest.py first,
# so this runs before tests load `config`/`server`/etc.
os.environ.setdefault("SPOTIFY_CLIENT_ID", "test-client-id")
os.environ.setdefault("SPOTIFY_CLIENT_SECRET", "test-client-secret")
os.environ.setdefault("SPOTIFY_CACHE_PATH", "/tmp/spotify-mcp-test-cache")
