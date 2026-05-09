"""One-shot probe: verify Spotify write access by creating + cleaning a test playlist."""

from client import SpotifyClient


def main() -> None:
    sp = SpotifyClient()
    me = sp.get("me")
    print("authed as:", me["id"])
    try:
        pl = sp.post(
            "me/playlists",
            json={"name": "probe-DELETE", "public": False, "description": "probe"},
        )
        print("WRITE OK:", pl["id"], pl["external_urls"]["spotify"])
        sp.delete(f"playlists/{pl['id']}/followers")
        print("cleaned up")
    except Exception as e:
        print("WRITE FAILED:", type(e).__name__, e)


if __name__ == "__main__":
    main()
