"""datapackage.json is a valid Data Package v2 descriptor of the stored
crimes.json, written last, and nginx opens only the public files (README.md,
Public files)."""

import hashlib
import json
import re
from importlib.metadata import version
from pathlib import Path
from types import SimpleNamespace

import dagster as dg
import httpx
import pytest
import respx
from jsonschema import Draft7Validator
from obstore.store import MemoryStore

from gtfs_zone_crimes.catalog import FEEDS_URL
from gtfs_zone_crimes.datapackage import build_datapackage
from gtfs_zone_crimes.pipeline import definitions
from gtfs_zone_crimes.pipeline.bucket import Bucket
from tests.test_bucket import SETTINGS

ROOT = Path(__file__).parent.parent
PROFILE = Draft7Validator(
    json.loads((ROOT / "tests/fixtures/datapackage-2.0.json").read_text())
)

DOC = {
    "generated_at": "2026-12-22T11:27:44+00:00",
    "feedCount": 1,
    "convictions": [],
    "pardons": [],
    "attribution": {
        "catalogs": [
            {
                "license": "CC0-1.0",
                "licenseUrl": "https://creativecommons.org/publicdomain/zero/1.0/",
                "name": "Mobility Database",
                "url": "https://mobilitydatabase.org",
            }
        ],
        "feeds": "Each feed's data belongs to its publisher.",
    },
}


class Recorder(Bucket):
    def __init__(self, failing=None):
        super().__init__(SETTINGS, store=MemoryStore())
        self.puts = []
        self.failing = failing

    def put_json(self, key, doc, public=True):
        if key == self.failing:
            raise OSError("no space")
        self.puts.append(key)
        return super().put_json(key, doc, public)


def test_shape():
    assert build_datapackage("crimes.json", b"{}", DOC) == {
        "$schema": "https://datapackage.org/profiles/2.0/datapackage.json",
        "name": "feed-crimes",
        "id": "https://gtfs.zone/data/feed-crimes/",
        "title": "Feed crimes",
        "homepage": "https://gtfs.zone/data/feed-crimes/",
        "created": "2026-12-22T11:27:44Z",
        "sources": [
            {"title": "Mobility Database", "path": "https://mobilitydatabase.org"}
        ],
        "resources": [
            {
                "name": "crimes",
                "path": "crimes.json",
                "format": "json",
                "mediatype": "application/json",
                "bytes": 2,
                "hash": f"sha256:{hashlib.sha256(b'{}').hexdigest()}",
            }
        ],
        "gtfs_zone": {
            "feed_url": "https://crimes.gtfs.zone/feed/{feedId}",
            "documentation": "https://github.com/gtfs-zone/gtfs-zone-crimes#crimesjson",
            "generators": [
                {
                    "name": name,
                    "version": version(name),
                    "url": f"https://github.com/gtfs-zone/{name}",
                }
                for name in (
                    "gtfs-zone-crimes",
                    "gtfs-zone-feed-fetch",
                    "gtfs-zone-vocab",
                )
            ],
        },
    }


@pytest.mark.parametrize("attribution", [None, "text", {}, {"catalogs": [{}]}])
def test_unknown_attribution_is_left_out(attribution):
    package = build_datapackage(
        "crimes.json", b"{}", DOC | {"attribution": attribution}
    )
    assert "sources" not in package
    PROFILE.validate(package)


def test_the_profile_rejects_a_broken_descriptor():
    package = build_datapackage("crimes.json", b"{}", DOC)
    del package["resources"][0]["name"]
    assert not PROFILE.is_valid(package)


def test_the_documentation_link_points_at_a_readme_heading():
    package = build_datapackage("crimes.json", b"{}", DOC)
    assert package["gtfs_zone"]["documentation"].endswith("#crimesjson")
    assert "\n### crimes.json\n" in (ROOT / "README.md").read_text()


@pytest.fixture
def run(monkeypatch):
    """Runs the asset against `bucket` with the judging stubbed out."""

    def run_against(bucket):
        monkeypatch.setattr(
            definitions,
            "BucketSettings",
            SimpleNamespace(from_env=lambda: None, zips_from_env=lambda: None),
        )
        monkeypatch.setattr(definitions, "Bucket", lambda _: bucket)
        monkeypatch.setattr(definitions, "fetch_slugs", lambda _: {})
        monkeypatch.setattr(
            definitions, "judge_session", lambda *_, **__: (DOC, {}, {})
        )
        monkeypatch.setattr(
            definitions, "push_heartbeat", lambda: bucket.puts.append("heartbeat")
        )
        with respx.mock:
            respx.get(FEEDS_URL).mock(httpx.Response(200, json={}))
            return definitions.crimes(dg.build_asset_context())

    return run_against


def test_is_the_last_file_written_and_describes_the_stored_bytes(run):
    bucket = Recorder()
    run(bucket)
    assert bucket.puts == [
        "state/records.json",
        "crimes.json",
        "datapackage.json",
        "heartbeat",
    ]
    doc = bucket.get_json("datapackage.json")
    assert next(iter(doc)) == "$schema"
    PROFILE.validate(doc)
    (resource,) = doc["resources"]
    stored = bucket.get("crimes.json")
    assert resource["bytes"] == len(stored)
    assert resource["hash"] == f"sha256:{hashlib.sha256(stored).hexdigest()}"


def test_a_failed_write_fails_the_run_and_keeps_crimes_json(run):
    bucket = Recorder(failing="datapackage.json")
    with pytest.raises(OSError, match="no space"):
        run(bucket)
    assert json.loads(bucket.get("crimes.json")) == DOC
    assert "heartbeat" not in bucket.puts


def test_nginx_opens_only_the_public_files_to_other_origins():
    conf = (ROOT / "nginx.conf").read_text()
    blocks = re.findall(r"^    location (.+?) \{\n(.*?)^    \}", conf, re.M | re.S)
    open_to_all = {
        name for name, body in blocks if "Access-Control-Allow-Origin" in body
    }
    proxied = {name for name, body in blocks if "proxy_pass" in body}
    assert open_to_all == proxied == {'~ "^/data/(crimes|datapackage)\\.json$"'}


def test_nginx_never_prefers_an_expired_copy():
    """An expired descriptor or crimes.json would not match the other's sha256."""
    conf = (ROOT / "nginx.conf").read_text()
    (stale,) = re.findall(r"proxy_cache_use_stale (.+?);", conf)
    assert "updating" not in stale.split()
    assert "proxy_cache_background_update" not in conf
