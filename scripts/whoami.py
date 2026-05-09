"""Print everything Spotify knows about the authenticated user, plus the client_id in use."""

import os

from client import SpotifyClient


def main() -> None:
    sp = SpotifyClient()
    me = sp.get("me")
    print("id          :", me["id"])
    print("display_name:", me.get("display_name"))
    print("email       :", me.get("email"))
    print("country     :", me.get("country"))
    print("product     :", me.get("product"))
    print()
    cid = os.getenv("SPOTIFY_CLIENT_ID", "")
    print("client_id (last 6):", cid[-6:] if cid else "(missing)")


if __name__ == "__main__":
    main()
