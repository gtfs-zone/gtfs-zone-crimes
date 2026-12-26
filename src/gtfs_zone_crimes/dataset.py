"""dataset.json: what the crimes bucket publishes, for the index at
gtfs.zone/data/, in the format of https://gtfs.zone/data/format/. Paths are
relative to where the site serves it, beside crimes.json under /data/."""

from __future__ import annotations

import hashlib
from datetime import UTC, datetime
from typing import Any

# The format, shared with the other gtfs.zone buckets.
SCHEMA = "https://gtfs.zone/data/dataset.schema.json"
VERSION = 1
SITE = "https://crimes.gtfs.zone"
SOURCE = "https://github.com/gtfs-zone/gtfs-zone-crimes"


def catalogs(attribution: object) -> list[dict[str, str]]:
    """The name and link of each catalog feeds.json credits."""
    listed = attribution.get("catalogs") if isinstance(attribution, dict) else None
    return [
        {"name": entry["name"], "url": entry["url"]}
        for entry in listed or []
        if entry.get("name") and entry.get("url")
    ]


def build_dataset(path: str, body: bytes, doc: dict[str, Any]) -> dict[str, Any]:
    """dataset.json for `doc`, the crimes.json stored at `path` as `body`."""
    modified = datetime.fromisoformat(doc["generated_at"]).astimezone(UTC)
    dataset: dict[str, Any] = {
        "id": "feed-crimes",
        "modified": modified.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "files": [
            {
                "path": path,
                "type": "application/json",
                "bytes": len(body),
                "sha256": hashlib.sha256(body).hexdigest(),
            }
        ],
        "feed_url": f"{SITE}/feed/{{feedId}}",
        "source": SOURCE,
    }
    if credit := catalogs(doc.get("attribution")):
        dataset["attribution"] = credit
    return {"$schema": SCHEMA, "version": VERSION, "datasets": [dataset]}
