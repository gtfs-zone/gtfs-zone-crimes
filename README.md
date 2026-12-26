# gtfs-zone-crimes

[crimes.gtfs.zone](https://crimes.gtfs.zone): crimes against the GTFS
specification, and the public feeds convicted of them. Every feed in the
[gtfs.zone catalog](https://globe.gtfs.zone) is put on trial daily; a feed that
fixes its problem is pardoned on the next run.

The crimes are opinions. Each one has a write-up in `content/crimes/` and a
check in `src/gtfs_zone_crimes/crimes/`.

## Crimes

| Crime | Judged on | Guilty when |
|---|---|---|
| Ultra high speed service | stop_times | A hop of 2 km or more faster than its mode allows (bus 250 km/h, rail 450, ferry 150, cable 100, anything 1,235); every hop gets at least a minute |
| Feed requires an API key | catalog | The static schedule is only listed behind a key |
| Beauty queen | shapes.txt | Median shape point spacing under 2 m, and shapes.txt is the largest file |
| Grand Central Everywhere | stops, stop_times | 20+ stations of at most 3 platforms served only by local buses, over a quarter of bus stops; coaches excluded |
| Russian doll | zip | Nested zip, files in a folder, OS junk, or non-GTFS files |
| Zip in name only | zip | Every entry stored uncompressed, over 1 MB |
| Groundhog Day | HTTP | No ETag or Last-Modified, or new validators on 3 of 7 runs with the same bytes |
| Every day is special | calendars | No weekly calendar and over 5,000 calendar_dates rows |
| Time travel | stop_times | A trip that arrives before it left, or leaves before it arrived |
| Invisible ink | routes | Text on route colour below 1.5:1 contrast |
| Le Cochon | all tables | 10% or more of the feed's bytes are rows nothing references (unused shapes, stops, trips, routes, services) |
| Null Island | stops | A stop at 0,0, or with latitude and longitude swapped |
| SHOUTING | stops, routes | Over half the stop or route long names in capitals |
| Eternal service | calendars | Service ends more than 5 years from today |
| Disguised as HTML | HTTP | 200 OK with HTML, JSON or XML instead of a zip |
| Expired | calendars | The last service date has passed |
| Dead link | catalog | Never answered, or down for 30 days |

## How it works

A Dagster code location in gtfs-zone-feed-catalog's instance runs after each
materialization of feed-catalog's `published_artifacts` (its daily catalog
run), in the instance's one heavy slot, so after or before the timetable-sites
shards:

1. Read `data.gtfs.zone/feeds.json`, timetable-sites' `globe.gtfs.zone/slugs.json`
   (each feed with a slug links to its page there)
   and the previous `crimes.json` and `state/records.json` from the crimes bucket.
2. Take each scheduled URL's response (status, ETag / Last-Modified, sha256,
   kind) from feed-catalog's download that day in `gtfs/index.json` of the
   `gtfs-zips` bucket, and read a zip from there when it needs judging. A URL
   not in the index (behind a key, ftp, or without `ZIPS_S3_ENDPOINT`) gets
   a conditional GET, hosts in parallel, one request at a time per host with
   a pause between them.
3. Judge each zip whose bytes changed (or that a new release has not judged)
   in a worker process watched for memory: the central directory for archive
   crimes, polars over the extracted tables for content crimes. Verdicts are
   cached per URL with the zip's sha256.
4. Judge the catalog crimes for every feed, carry conviction dates forward,
   turn acquittals into pardons, and publish `crimes.json`,
   then `datapackage.json`.

The site (`web/`) is a Vite app on gtfs-zone-web-common that renders
`crimes.json`, which its nginx proxies from the bucket at `/data/crimes.json`.

## Public files

Both are open to cross-origin reads and refresh after each run.

| URL | What it is |
|---|---|
| <https://crimes.gtfs.zone/data/crimes.json> | Every crime with its counts, every conviction with its evidence, and recent pardons |
| <https://crimes.gtfs.zone/data/datapackage.json> | [Data Package](https://datapackage.org/standard/data-package/) v2 descriptor of the above, listed at <https://gtfs.zone/data/>: `created` (`generated_at` of `crimes.json`), the file with its size and sha256, and the catalogs credited. Written last, so a failed run leaves the previous one |

What the standard does not cover is under `gtfs_zone`: `feed_url` (a feed's rap
sheet page by feed id), `documentation` (the section below) and `generators`
(this package and the libraries that decide verdicts, with the versions that ran).

### crimes.json

| Key | Meaning |
|---|---|
| `generated_at` | When the run built the file, ISO 8601 in UTC |
| `feedCount` | Feeds on trial: catalog feeds with a scheduled URL, without those whose service has ended |
| `crimes` | One record per crime, in the site's order |
| `convictions` | One record per crime and guilty feed, by crime, then the most prominent first |
| `pardons` | One record per feed that stopped committing a crime in the last 90 days, newest first |
| `feeds` | The feeds named in `convictions` or `pardons`, by feed id |
| `attribution` | Credits copied from <https://data.gtfs.zone/feeds.json>: `catalogs` (`name`, `url`, `license`, `licenseUrl`) and `feeds`, a sentence on the feeds' own terms. Absent when feeds.json has none |

`crimes[]`:

| Field | Meaning |
|---|---|
| `slug` | The crime's id; its page is `https://crimes.gtfs.zone/crime/<slug>` |
| `scope` | What it is judged on: `catalog` (catalog entry, HTTP response and calendar facts), `archive` (the zip's file list) or `content` (the tables) |
| `convicted` | Convictions in this file |
| `judged` | Feeds that could be judged in this run. A feed that could not be keeps its earlier conviction, so it can be in `convicted` and not here |
| `revision` | Version of the rule, raised when a change to it could acquit unchanged feeds |

`convictions[]`:

| Field | Meaning |
|---|---|
| `crime`, `feedId` | The crime's `slug` and the feed's id in the gtfs.zone catalog |
| `since` | Date of the first run that convicted the feed, without a pardon since |
| `summary` | The evidence in one line |
| `metric` | Size of the offence, in a unit of the crime's own; larger is worse. Optional |
| `details` | Lines of evidence, such as the trips or stops at fault. Optional |
| `refs` | For each line of `details`, the objects it names: `type` (`stop` or `route`), `id`, `text` (the words naming it) and `at` (their UTF-16 offset in the line). Optional |

`pardons[]`:

| Field | Meaning |
|---|---|
| `crime`, `feedId`, `since`, `summary` | As in the conviction that was lifted |
| `pardoned` | Date of the run that acquitted the feed |
| `revision` | The crime's `revision` at that run |

`feeds{}`, where every field but `name` is optional:

| Field | Meaning |
|---|---|
| `name`, `subtitle` | The feed's name in the catalog, and what tells it from its namesakes |
| `place` | Municipality, subdivision and country, as far as known |
| `url` | The scheduled URL that was judged |
| `realtime` | The first URL open without a key of each realtime role: `vehicles`, `trip_updates`, `alerts` or `realtime` (type not declared) |
| `trips` | Rows in trips.txt |
| `slug` | The feed's page is `https://globe.gtfs.zone/<slug>/` |

## Commands

```bash
uv sync --all-extras
uv run crimes judge                         # judge every feed into web/dev-data
CRIMES_FEEDS=f-2f033a022e uv run crimes judge  # only these feed ids
pnpm install && pnpm dev                    # the site on :8081, reading web/dev-data
scripts/check.sh                            # everything CI checks
```

## Environment variables

| Variable | Default | What it does |
|---|---|---|
| `CRIMES_CONCURRENCY` | 8 | Hosts downloaded from at once |
| `CRIMES_PER_HOST_DELAY_SECONDS` | 1.0 | Pause between requests to one host |
| `CRIMES_TIMEOUT_SECONDS` | 120 | Per-request timeout |
| `CRIMES_MAX_DOWNLOAD_BYTES` | 2000000000 | Downloads and stored zips larger than this are not judged |
| `CRIMES_WORKERS` | 2 | Zips judged at once, each in its own process |
| `CRIMES_WORKER_MEMORY` | 5000000000 | Resident bytes a judging process may reach before it is killed and the zip left unjudged |
| `CRIMES_WORKDIR` | `$TMPDIR` | Downloads and extracted tables |
| `CRIMES_FEEDS` | | Comma-separated feed ids to judge, for local runs |
| `POLARS_MAX_THREADS` | cores | Threads per judging process |
| `S3_ENDPOINT` `S3_BUCKET` `S3_ACCESS_KEY` `S3_SECRET_KEY` `S3_REGION` | | The crimes bucket (`crimes.gtfs.zone`) |
| `ZIPS_S3_ENDPOINT` `ZIPS_S3_BUCKET` `ZIPS_S3_ACCESS_KEY` `ZIPS_S3_SECRET_KEY` `ZIPS_S3_REGION` | | feed-catalog's schedule bucket (`gtfs-zips`), read only; unset downloads every URL |
| `GATUS_URL` `GATUS_TOKEN` `GATUS_ENDPOINT_KEY` | | Heartbeat after a publish (`data_crimes-publish`) |

## Cost

Measured on 152 feeds (1.1 GB of zips): 33 s of judging, 6.5 min wall clock,
almost all of it polite downloading. Entur (535 MB zip, 2.4 GB of shapes)
judges in 4.4 s at a 3 GB peak. A first run over all ~4,800 reachable feeds
(about 17 GB) takes one to two hours; later runs read only the zips that
changed, from the store.

## Data

Feeds come from the Transitland Atlas (CC-BY 4.0), the Mobility Database (CC0)
and the National Transit Database (FTA), through gtfs-zone-feed-catalog; their
attribution is carried in `crimes.json`. Each feed belongs to its publisher.

## License

AGPL-3.0-or-later.
