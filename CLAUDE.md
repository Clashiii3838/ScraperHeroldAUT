# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

An HTTP-based scraper targeting **herold.at** (Austrian yellow pages) to find local businesses without websites — used for cold outreach by a web agency. Output is CSV and optionally Excel.

No browser required. Herold.at uses the Qwik framework; listings are delivered via `q-data.json` endpoints as a serialized object graph. The scraper fetches these directly with `urllib.request`.

## Setup & running

```bash
pip install -r requirements.txt       # pandas + openpyxl are the only runtime deps

python scraper.py --category elektriker --city wien
python scraper.py --category maler --city graz --max-pages 5 --excel --no-website-only
python scraper.py --list-categories
python scraper.py --list-cities
```

Output defaults to `leads_{category}_{city}.csv`. `--delay` changes the between-page wait (default 1.5s).

## Architecture

Two source files:

- **`config.py`** — all static data and CLI parsing. `CATEGORIES` and `CITIES` dicts map user-facing keys to `(herold-slug, display-name)`. `build_qdata_url()` builds the API URL with `urllib.parse.quote()` to handle umlaut slugs. `parse_args()` validates input and sets the output filename.
- **`scraper.py`** — all scraping logic, fully synchronous. Flow: `main()` → `scrape()` → per-page `fetch_qdata()` + `_find_listings()` + `parse_listing()` → `save_results()`.

## Key implementation details

**Qwik `q-data.json` format**
The response is `{"_entry": "...", "_objs": [...]}`. Every string value inside dicts is a **base36 index** into `_objs` (e.g. `"dc"` = `int("dc", 36)` = 444). `_deref()` resolves these recursively up to a given depth. Business listing objects are identified by having all of `{name, address, contacts, slug, sid}` as keys — there are ~30 per page.

**Pagination**
The `_objs` entry with keys `{currentPage, totalPages, totalItems, pageSize}` holds pagination info. Seite-N URL: `/gelbe-seiten/{city}/{category}/seite/{N}/q-data.json`.

**Contact extraction**
Each listing's `contacts` array contains typed entries (`PHONE`, `URL`, `EMAIL`, `FAX`, `FACEBOOK`). Only the first of each relevant type is kept. Herold delivers phone numbers as `"43 1 1234567"` (no leading `+`); `_format_phone()` prepends it.

**Website filtering**
`BLOCKED_DOMAINS` excludes social media and directory sites from counting as a real business website.

**City/region slugs**
Wien has its own city-level URL. All other locations use Bundesland (state) slugs — e.g. `graz` maps to `steiermark`. Slugs with umlauts (e.g. `bäckereien`, `kärnten`) are URL-encoded by `build_qdata_url()`. All 25 category slugs and 16 location slugs were verified live against the Herold API (April 2026).

**Deduplication**
`save_results()` drops duplicate rows by `(Name, Adresse)` only. A second dedup by `(Name, Telefon)` was removed because it incorrectly merged distinct businesses that share a name but have no phone number listed.

**Output columns**: `Hat_Website, Name, Telefon, Adresse, Website, Email, Kategorie, Stadt, Herold_URL`

## Debug tool

`debug_html.py` — Playwright-based script that intercepts all network responses and saves the page HTML. Used to reverse-engineer the Qwik API when slugs or data structures change. Requires `playwright install chromium`.
