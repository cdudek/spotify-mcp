# spotify-mcp

[![CI](https://github.com/cdudek/spotify-mcp/actions/workflows/ci.yml/badge.svg)](https://github.com/cdudek/spotify-mcp/actions/workflows/ci.yml)
[![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

A personal [Model Context Protocol](https://modelcontextprotocol.io) server that
exposes the Spotify Web API to Claude. Built because the default Spotify
connector silently truncates long playlists. This one batches adds in chunks of
100 (Spotify's hard limit), tracks Spotify's 2026 API migration to the new
`/me/playlists` and `/playlists/{id}/items` endpoints, and lets Claude verify
counts after every operation.

## Tools exposed

| Tool | Purpose |
| --- | --- |
| `whoami` | Identity check — returns the authenticated Spotify user. |
| `search_tracks(query, limit)` | Search for tracks; returns top matches with URIs. |
| `search_tracks_batch(queries)` | Resolve a list of names to URIs in one batch. |
| `create_playlist(name, description, public)` | Create an empty playlist. |
| `add_tracks_to_playlist(id, uris, position)` | Append tracks; auto-batches at 100. |
| `get_playlist(id)` | Full playlist + paginated track list. |
| `list_my_playlists(limit)` | List your playlists (most recent first). |
| `remove_tracks_from_playlist(id, uris)` | Remove all occurrences of given tracks. |
| `reorder_playlist(id, range_start, insert_before, range_length)` | Reorder tracks. |
| `update_playlist_details(id, name, description, public)` | Rename / edit / change visibility. |

## Setup

### 1. Create a Spotify developer app

1. Go to https://developer.spotify.com/dashboard.
2. Click **Create app**.
3. Set the redirect URI to `http://127.0.0.1:8080/callback` (or whatever you prefer; match it in `.env`).
4. Save, then copy the **Client ID** and **Client Secret**.
5. Under **User Management**, add your own Spotify account email — apps in development mode require this for write access.

### 2. Install

Requires Python 3.12+ and [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/cdudek/spotify-mcp.git
cd spotify-mcp
uv sync
```

### 3. Configure credentials

```bash
cp .env.example .env
# Edit .env with your Client ID and Secret
```

### 4. First-run authorization

```bash
uv run spotify-mcp
```

A browser opens, you log into Spotify and approve the scopes, and the redirect
caches a refresh token at `~/.spotify-mcp-cache`. After that the server runs
silently. Press `Ctrl+C` to stop.

The server listens on `http://127.0.0.1:8765/mcp` (configurable via `MCP_HOST`,
`MCP_PORT`, `MCP_PATH` in `.env`).

### 5. Register with Claude Desktop

Edit `~/Library/Application Support/Claude/claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "spotify-personal": {
      "command": "npx",
      "args": [
        "-y",
        "mcp-remote",
        "http://127.0.0.1:8765/mcp",
        "--transport",
        "http-only"
      ]
    }
  }
}
```

Restart Claude Desktop. `spotify-personal` should appear in the tool panel.

### Or, register with Claude Code

```bash
claude mcp add spotify-personal --scope user -- \
  npx -y mcp-remote http://127.0.0.1:8765/mcp --transport http-only
```

Verify with `claude mcp list`.

## Architecture

```
src/
├── main.py             # console-script entry
├── config.py           # env-driven settings (frozen dataclass)
├── server.py           # FastMCP instance + run()
├── clients/
│   ├── auth.py         # Spotify OAuth: code flow, refresh, on-disk cache
│   └── spotify.py      # httpx wrapper: get / post / put / delete / paginate
└── tools/              # MCP tool definitions, split by domain
    ├── search.py
    ├── playlists.py
    ├── user.py
    └── _summary.py     # shared track-trimming helper
```

The server speaks **streamable HTTP** so you own the process and see live logs.
Claude Desktop reaches it via [`mcp-remote`](https://www.npmjs.com/package/mcp-remote),
which bridges Claude's stdio expectations to the local HTTP endpoint.

## Development

```bash
# install dev dependencies
uv sync --dev

# run the four CI gates locally
uv run ruff format --check .
uv run ruff check .
uv run mypy src
uv run pytest
```

Or all at once:

```bash
uv run ruff format --check . && uv run ruff check . && uv run mypy src && uv run pytest
```

### Probing the live API

`scripts/` contains a few one-shot diagnostic tools that hit the real Spotify API:

| Script | Use |
| --- | --- |
| `scripts/whoami.py` | Print the authed account + client_id (last 6 chars). |
| `scripts/probe.py` | Create + clean up a test playlist; verifies write access. |
| `scripts/probe_full.py` | Full create / add / reorder / remove / cleanup cycle. |

```bash
uv run python scripts/probe_full.py
```

## Spotify API migration notes (Feb 2026)

Spotify silently restructured several endpoints. This project targets the
post-migration shape:

| Old | New |
| --- | --- |
| `POST /v1/users/{id}/playlists` | `POST /v1/me/playlists` |
| `POST /v1/playlists/{id}/tracks` | `POST /v1/playlists/{id}/items` (`{uris}`) |
| `PUT /v1/playlists/{id}/tracks` | `PUT /v1/playlists/{id}/items` |
| `DELETE` body `{tracks: [{uri}]}` | `DELETE` body `{positions: [int], snapshot_id}` |
| `playlist.tracks.total` | `total` only via `/playlists/{id}/items` |
| `items[i].track` (object) | `items[i].item` (object); `track` is now a boolean is-track flag |

For new dev-mode apps, the old endpoints return `403 Forbidden` with no useful
detail. If you see that pattern, your User Management list is fine — it's an
endpoint deprecation.

## License

[MIT](LICENSE)
