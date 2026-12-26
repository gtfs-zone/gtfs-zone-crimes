"""datapackage.json: the Data Package v2 descriptor of what the crimes bucket
publishes (https://datapackage.org/standard/data-package/). Paths are relative
to where the site serves it, beside crimes.json under /data/."""

from __future__ import annotations

import hashlib
from datetime import UTC, datetime
from importlib.metadata import version
from typing import Any

PROFILE = "https://datapackage.org/profiles/2.0/datapackage.json"
SITE = "https://crimes.gtfs.zone"
PAGE = "https://gtfs.zone/data/feed-crimes/"
REPO = "https://github.com/gtfs-zone"
DOCUMENTATION = f"{REPO}/gtfs-zone-crimes#crimesjson"
# This package, then the libraries that decide verdicts: feed-fetch sniffs
# responses and locates the tables in a zip, vocab maps route types to the
# families speed limits are set for.
GENERATORS = ("gtfs-zone-crimes", "gtfs-zone-feed-fetch", "gtfs-zone-vocab")


def catalogs(attribution: object) -> list[dict[str, str]]:
    """The name and link of each catalog feeds.json credits."""
    listed = attribution.get("catalogs") if isinstance(attribution, dict) else None
    return [
        {"title": entry["name"], "path": entry["url"]}
        for entry in listed or []
        if entry.get("name") and entry.get("url")
    ]


def build_datapackage(path: str, body: bytes, doc: dict[str, Any]) -> dict[str, Any]:
    """datapackage.json for `doc`, the crimes.json stored at `path` as `body`."""
    created = datetime.fromisoformat(doc["generated_at"]).astimezone(UTC)
    package: dict[str, Any] = {
        "$schema": PROFILE,
        "name": "feed-crimes",
        "id": PAGE,
        "title": "Feed crimes",
        "homepage": PAGE,
        "created": created.strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    if sources := catalogs(doc.get("attribution")):
        package["sources"] = sources
    package["resources"] = [
        {
            "name": "crimes",
            "path": path,
            "format": "json",
            "mediatype": "application/json",
            "bytes": len(body),
            "hash": f"sha256:{hashlib.sha256(body).hexdigest()}",
        }
    ]
    package["gtfs_zone"] = {
        "feed_url": f"{SITE}/feed/{{feedId}}",
        "documentation": DOCUMENTATION,
        "generators": [
            {"name": name, "version": version(name), "url": f"{REPO}/{name}"}
            for name in GENERATORS
        ],
    }
    return package
