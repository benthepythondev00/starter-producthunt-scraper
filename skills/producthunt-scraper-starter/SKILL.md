---
name: producthunt-scraper-starter
description: Fetch Product Hunt launches (trending, daily, keyword search or topic) with the Product Hunt Scraper Apify Actor, returning one structured row per launch with product name, tagline, Product Hunt URL, product id, hunter, launch time and trending score. Use for Product Hunt launch tracking, startup discovery, launch history exports and competitor launch research.
---

# Product Hunt Scraper Starter

## What this skill does

This skill runs the public [Product Hunt Scraper Apify Actor](https://apify.com/benthepythondev/producthunt-scraper) and returns one structured row per Product Hunt launch. Each row carries `name`, `tagline`, `product_hunt_url`, `product_id`, `hunter_name`, `launch_date`, `trending_score` and `scraped_at`. No Product Hunt account, login or OAuth token is needed; the Actor reads Product Hunt's public Atom feed.

Use it when a task asks for Product Hunt launches, daily or trending startup discoveries, keyword-filtered launch lists, topic feeds, or a CSV of new products. Do not use it for upvotes, comments, reviews, maker emails or historical archives: the public feed does not expose those.

## Setup

1. Get an Apify API token from [Apify Console](https://console.apify.com/settings/integrations) and export it as `APIFY_TOKEN`.
2. Run the bundled starter from this repository:

```bash
python3 python/fetch_producthunt.py --mode trending --max-results 10 --csv launches.csv
```

3. Or call the Actor directly:

```bash
curl -sS -X POST "https://api.apify.com/v2/acts/benthepythondev~producthunt-scraper/run-sync-get-dataset-items?maxTotalChargeUsd=0.02005&memory=1024" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"scrapeMode":"trending","maxResults":10}'
```

## Inputs

| Field | Type | Notes |
| --- | --- | --- |
| `scrapeMode` | string | `trending`, `daily`, `search` or `topic`; starter default `trending` |
| `searchQuery` | string | Keyword matched against name or tagline; required for `search` mode |
| `topic` | string | Topic slug such as `artificial-intelligence` or `developer-tools`; required for `topic` mode |
| `date` | string | `YYYY-MM-DD`; accepted in `daily` mode for schema compatibility |
| `maxResults` | integer | 1 to 500; Actor default 50, starter default 10; the feed holds about 50 launches |

## Output fields

| Field | Meaning |
| --- | --- |
| `name`, `tagline` | Product name and tagline from the feed |
| `product_hunt_url`, `product_id` | Product Hunt page URL and numeric id |
| `hunter_name`, `launch_date`, `scraped_at` | Poster, launch timestamp and scrape timestamp |
| `trending_score` | Position-based score from 100 down to 1 |
| `product_slug` | Starter-derived slug from `product_hunt_url` |
| `launch_date_utc` | Starter-derived ISO 8601 UTC timestamp |
| `launch_age_hours` | Starter-derived hours between launch and scrape |
| `upvotes`, `comments_count`, `reviews_count`, `reviews_rating`, `topics`, `thumbnail`, `maker_names`, `featured`, `description`, `url` | Returned by the Actor with default or empty values because the public feed does not expose them |

## Cost rule

The Free Apify plan charges $0.002 per result ($2.00 per 1,000 results) plus a $0.00005 Actor Start event. Higher plans pay from $0.0014 per result. Keep `maxResults` small for exploration, pass `maxTotalChargeUsd`, and inspect the request with `--dry-run` before spending. Use `memory=1024` so the start event is charged once.

## Files

- `python/fetch_producthunt.py` and `node/fetch_producthunt.mjs`: zero-dependency CLIs with `--dry-run`, `--output` and `--csv`
- `examples/sample-input.json` and `examples/sample-output.json`: real input and output from public run `Jrx89RRsftiyV1eKi`
- `docs/starter-research.md`: live pricing and competitor notes
- `llms.txt`: compact repository map
