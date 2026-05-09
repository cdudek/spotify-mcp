"""End-to-end probe: create, add, reorder, remove, then clean up."""

from client import SpotifyClient


def main() -> None:
    sp = SpotifyClient()

    pl = sp.post("me/playlists", json={"name": "probe-FULL", "public": False})
    pid = pl["id"]
    print("CREATE OK:", pid)

    sp.post(
        f"playlists/{pid}/items",
        json={
            "uris": [
                "spotify:track:4iV5W9uYEdYUVa79Axb7Rh",
                "spotify:track:0VjIjW4GlUZAMYd2vXMi3b",
            ]
        },
    )
    print("ADD OK")

    sp.put(
        f"playlists/{pid}/items",
        json={"range_start": 1, "insert_before": 0, "range_length": 1},
    )
    print("REORDER OK")

    snap = sp.get(f"playlists/{pid}", fields="snapshot_id")["snapshot_id"]
    sp.delete(
        f"playlists/{pid}/items",
        json={"positions": [0], "snapshot_id": snap},
    )
    print("REMOVE OK")

    sp.delete(f"playlists/{pid}/followers")
    print("CLEANUP OK")


if __name__ == "__main__":
    main()
