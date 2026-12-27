## v0.16.0 (2026-12-27)

### Feat

- link the published data from the site

## v0.15.0 (2026-12-26)

### Feat

- describe the published data with a Data Package descriptor

## v0.14.0 (2026-12-26)

### Feat

- name the schema in dataset.json
- describe the published data in dataset.json

### Fix

- point feed links and slugs.json at globe.gtfs.zone
- shouting skips names mostly in caseless scripts

## v0.13.1 (2026-12-01)

### Fix

- **deps**: update dependency gtfs-zone-web-common to v7

## v0.13.0 (2026-11-25)

### Feat

- **feeds**: link each feed to its sites.gtfs.zone page from slugs.json, list.gtfs.zone without a slug

## v0.12.0 (2026-11-24)

### Feat

- **pipeline**: run crimes after feed-catalog's published_artifacts instead of the 14:00 UTC schedule
- **pipeline**: judge feeds on feed-catalog's downloads from the gtfs-zips store, GET only for URLs missing from its index

## v0.11.0 (2026-11-20)

### Feat

- **pipeline**: tag crimes runs gtfs.zone/memory: heavy

## v0.10.1 (2026-11-19)

### Refactor

- download, sniff and zip facts from gtfs-zone-feed-fetch

## v0.10.0 (2026-11-05)

### Feat

- **supersonic**: speed limits keyed on gtfs-zone-vocab route type families

## v0.9.0 (2026-11-05)

### Feat

- **pipeline**: bucket over obstore instead of boto3

## v0.8.1 (2026-11-01)

### Fix

- **content**: new taglines for le-cochon and shouting

## v0.8.0 (2026-11-01)

### Feat

- **evidence**: link stops and routes to edit.gtfs.zone

## v0.7.0 (2026-11-01)

### Feat

- **le-cochon**: convict feeds where 10% or more of the bytes are unreferenced rows
- **supersonic**: mark stops reached and left at similar speeds as likely misplaced
- **time-travel**: mark 22h+ rewinds as likely midnight mistakes

## v0.6.0 (2026-10-31)

### Feat

- **seo**: prerender crime pages and publish a sitemap

## v0.5.0 (2026-10-31)

### Feat

- list crimes in a hand-ranked order, most notable first

## v0.4.0 (2026-10-28)

### Feat

- **web**: link the GitHub repo from the navbar

## v0.3.0 (2026-10-28)

### Feat

- pardon only within a rule revision and route on paths

## v0.2.1 (2026-10-28)

### Fix

- **web**: stop the theme toggle tooltip from widening the page

## v0.2.0 (2026-10-28)

### Feat

- judge only running service and rank convictions by feed size

### Fix

- **web**: stop horizontal page scroll on narrow screens

## v0.1.1 (2026-10-27)

### Fix

- pin sqlalchemy below 2.1 for the psycopg2 driver

## v0.1.0 (2026-10-27)

### Feat

- crimes.gtfs.zone
