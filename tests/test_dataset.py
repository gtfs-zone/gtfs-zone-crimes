"""dataset.json's shape, order and omissions, and nginx's public routes
(README.md, Public files)."""

import hashlib
import json
import re
from pathlib import Path
from types import SimpleNamespace

import dagster as dg
import httpx
import pytest
import respx
from obstore.store import MemoryStore

from gtfs_zone_crimes.catalog import FEEDS_URL
from gtfs_zone_crimes.dataset import build_dataset
from gtfs_zone_crimes.pipeline import definitions
from gtfs_zone_crimes.pipeline.bucket import Bucket
from tests.test_bucket import SETTINGS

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
    assert build_dataset("crimes.json", b"{}", DOC) == {
        "$schema": "https://gtfs.zone/data/dataset.schema.json",
        "version": 1,
        "datasets": [
            {
                "id": "feed-crimes",
                "modified": "2026-12-22T11:27:44Z",
                "files": [
                    {
                        "path": "crimes.json",
                        "type": "application/json",
                        "bytes": 2,
                        "sha256": hashlib.sha256(b"{}").hexdigest(),
                    }
                ],
                "feed_url": "https://crimes.gtfs.zone/feed/{feedId}",
                "source": "https://github.com/gtfs-zone/gtfs-zone-crimes",
                "attribution": [
                    {
                        "name": "Mobility Database",
                        "url": "https://mobilitydatabase.org",
                    }
                ],
            }
        ],
    }


@pytest.mark.parametrize("attribution", [None, "text", {}, {"catalogs": [{}]}])
def test_unknown_attribution_is_left_out(attribution):
    doc = DOC | {"attribution": attribution}
    (dataset,) = build_dataset("crimes.json", b"{}", doc)["datasets"]
    assert "attribution" not in dataset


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
        "dataset.json",
        "heartbeat",
    ]
    doc = bucket.get_json("dataset.json")
    assert next(iter(doc)) == "$schema"
    (dataset,) = doc["datasets"]
    stored = bucket.get("crimes.json")
    assert dataset["files"][0]["bytes"] == len(stored)
    assert dataset["files"][0]["sha256"] == hashlib.sha256(stored).hexdigest()


def test_a_failed_write_fails_the_run_and_keeps_crimes_json(run):
    bucket = Recorder(failing="dataset.json")
    with pytest.raises(OSError, match="no space"):
        run(bucket)
    assert json.loads(bucket.get("crimes.json")) == DOC
    assert "heartbeat" not in bucket.puts


def test_nginx_opens_only_the_public_files_to_other_origins():
    conf = (Path(__file__).parent.parent / "nginx.conf").read_text()
    blocks = re.findall(r"^    location (.+?) \{\n(.*?)^    \}", conf, re.M | re.S)
    open_to_all = {
        name for name, body in blocks if "Access-Control-Allow-Origin" in body
    }
    proxied = {name for name, body in blocks if "proxy_pass" in body}
    assert open_to_all == proxied == {'~ "^/data/(crimes|dataset)\\.json$"'}
