# Product Hunt Scraper Starter: Python and Node.js CLI for Daily Launches

Run the [Product Hunt Scraper Apify Actor](https://apify.com/benthepythondev/producthunt-scraper) from a terminal with zero third-party dependencies. Pick trending launches, a day, a keyword or a topic, and get one structured row per Product Hunt launch: product name, tagline, Product Hunt URL, product id, hunter, launch timestamp and a feed-position trending score. Python 3.9+ and Node.js 18+ clients share the same flags.

The Actor reads Product Hunt's public Atom feed, so it needs no Product Hunt account, login or GraphQL token. This starter handles the Apify API request, input validation, the worst-case spending cap, a dry-run preview, JSON output and flat CSV export. You need a free Apify API token.

## Quick start

1. Create a free Apify account and copy an API token from [Apify Console - API and Integrations](https://console.apify.com/settings/integrations). The Free plan includes $5 of monthly platform usage.
2. Export the token in your shell:

```bash
export APIFY_TOKEN="apify_api_..."
```

3. Fetch the current trending launches with Python:

```bash
python3 python/fetch_producthunt.py --mode trending --max-results 10
```

4. Or run the same query with Node.js 18+:

```bash
node node/fetch_producthunt.mjs --mode trending --max-results 10
```

Both commands print a JSON array of launch rows. Add `--csv launches.csv` for a spreadsheet file, or `--output launches.json` to save the rows.

### curl equivalent

```bash
curl -sS -X POST "https://api.apify.com/v2/acts/benthepythondev~producthunt-scraper/run-sync-get-dataset-items?maxTotalChargeUsd=0.02005&memory=1024" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"scrapeMode":"trending","maxResults":10}'
```

## What is included

| File | Purpose |
| --- | --- |
| `python/fetch_producthunt.py` | Zero-dependency Python CLI for `run-sync-get-dataset-items`, with JSON and CSV output |
| `node/fetch_producthunt.mjs` | Zero-dependency Node.js 18+ ESM CLI with the same flags |
| `examples/sample-input.json` | Ready input for two trending launches |
| `examples/sample-output.json` | Two real rows from public actor run `Jrx89RRsftiyV1eKi` on December 16, 2026 (dataset `JuyPEO1dgychyvRVf`) |
| `tests/test_starter.py` | Unit tests for input mapping, derived fields, CSV output and both CLIs in dry-run mode |
| `docs/starter-research.md` | Live pricing, competitor table and verification notes |
| `schema/input-schema.json` | Input schema copied from the live default build |
| `schema/dataset-schema.json` | Dataset view schema copied from the live default build |
| `schema/actor-snapshot.json` | Live actor identity, per-plan pricing and sample run snapshot |
| `skills/producthunt-scraper-starter/SKILL.md` | Agent Skill for coding assistants |
| `llms.txt` | Short machine-readable map for coding agents |

## Modes and CLI options

The Actor has four scrape modes:

| Mode | What it does |
| --- | --- |
| `trending` | Reads the live Product Hunt public feed and ranks launches by feed position (default) |
| `daily` | Reads the same live feed. Accept `--date YYYY-MM-DD` for schema compatibility; the feed is not date-addressable |
| `search` | Pulls the feed and keeps launches whose name or tagline contains `--query` (case-insensitive). If nothing matches, the Actor returns the full feed |
| `topic` | Sends `--topic` as the feed category parameter, for example `artificial-intelligence` |

| Option | Python | Node.js | Description |
| --- | --- | --- | --- |
| Mode | `--mode search` | `--mode search` | `trending`, `daily`, `search` or `topic` (default: `trending`) |
| Query | `--query "AI"` | `--query "AI"` | Keyword matched against product name or tagline (required for search mode) |
| Topic | `--topic artificial-intelligence` | `--topic artificial-intelligence` | Priority topic slug (required for topic mode) |
| Date | `--date 2026-12-16` | `--date 2026-12-16` | Launch date in YYYY-MM-DD format (daily mode) |
| Max results | `--max-results 10` | `--max-results 10` | Maximum launches to return, 1 to 500 (default: 10) |
| Spending cap | `--max-charge 0.05` | `--max-charge 0.05` | Sent as Apify `maxTotalChargeUsd`. Default: computed worst case from `maxResults` and memory |
| Timeout | `--timeout 120` | `--timeout 120` | Apify run timeout in seconds |
| Memory | `--memory 1024` | `--memory 1024` | Apify run memory in MB (minimum 1024, default 1024) |
| JSON file | `--output rows.json` | `--output rows.json` | Write full rows to a file |
| CSV file | `--csv rows.csv` | `--csv rows.csv` | Write the flat launch table |
| Dry run | `--dry-run` | `--dry-run` | Print the exact request, input and charge cap without calling Apify |

Examples:

```bash
# Trending launches saved as CSV
python3 python/fetch_producthunt.py --mode trending --max-results 25 --csv trending.csv

# Keyword search with a spending cap
python3 python/fetch_producthunt.py --mode search --query "AI" --max-results 20 --max-charge 0.05 --csv ai-launches.csv

# Topic feed as full JSON output
node node/fetch_producthunt.mjs --mode topic --topic developer-tools --max-results 15 --output devtools.json

# Check the request without spending anything
python3 python/fetch_producthunt.py --mode trending --max-results 10 --dry-run
```

## Output fields

The Actor returns one row per launch with these fields:

| Field | Meaning |
| --- | --- |
| `name`, `tagline` | Product name and one-line tagline from the feed |
| `product_hunt_url`, `product_id` | Product Hunt page URL and numeric product id |
| `hunter_name` | Hunter who posted the launch |
| `launch_date` | Published timestamp from the feed, preserving its original offset |
| `trending_score` | Position-based score from 100 down to 1, higher for launches nearer the top of the feed |
| `scraped_at` | Actor scrape timestamp |
| `url`, `description`, `thumbnail`, `topics`, `maker_names` | Returned by the Actor; the public feed does not expose most of these, so they come back empty or null |
| `upvotes`, `comments_count`, `reviews_count`, `reviews_rating`, `featured` | Returned with default values because the public feed does not expose engagement counts |

The starter keeps every Actor field and adds three fields that make launches easier to filter and load into a warehouse:

| Field | Meaning |
| --- | --- |
| `product_slug` | Slug parsed from `product_hunt_url`, for example `stoic-browser` |
| `launch_date_utc` | `launch_date` converted to an ISO 8601 UTC timestamp |
| `launch_age_hours` | Hours between `launch_date` and `scraped_at`, rounded to one decimal place |

The CSV column order is: `name, tagline, product_hunt_url, product_slug, product_id, hunter_name, launch_date, launch_date_utc, launch_age_hours, trending_score, scraped_at, url, description, upvotes, comments_count, reviews_count, reviews_rating, topics, thumbnail, maker_names, featured`. Arrays are joined with `; ` in CSV cells.

## Real output

This row came from the public actor run `Jrx89RRsftiyV1eKi` on December 16, 2026 with dataset `JuyPEO1dgychyvRVf`, using `{"scrapeMode":"trending","maxResults":5}`. The starter adds `product_slug`, `launch_date_utc` and `launch_age_hours`.

```json
{
  "name": "Stoic Browser",
  "tagline": "Browser where each agent gets its own signed-in workspace",
  "product_hunt_url": "https://www.producthunt.com/products/stoic-browser",
  "product_id": "1362421",
  "hunter_name": "Khoa Nguyen",
  "launch_date": "2026-12-14T22:15:00-08:00",
  "trending_score": 100,
  "scraped_at": "2026-12-16T01:33:40.816527",
  "product_slug": "stoic-browser",
  "launch_date_utc": "2026-12-15T06:15:00Z",
  "launch_age_hours": 19.3
}
```

This launch held the top feed position at scrape time, with a trending score of 100 and a launch timestamp 19.3 hours before the run.

## Pricing and limits

- Apify lists this Actor from $1.60 per 1,000 results (Gold). The live pay-per-event grid on December 16, 2026 is: Free $0.002 per result ($2.00 per 1,000), Bronze $0.0018 ($1.80), Silver $0.0017 ($1.70), Gold $0.0016 ($1.60), Platinum $0.0015 ($1.50), Diamond $0.0014 ($1.40).
- The Actor Start event adds $0.00005 on the Free plan, $0.000045 on Bronze, $0.0000425 on Silver, $0.00004 on Gold, $0.0000375 on Platinum and $0.000035 on Diamond. The starter sends `memory=1024` so the start event is charged once.
- Pass `--max-charge` to set Apify `maxTotalChargeUsd`. Without it, the starter computes the Free-plan worst case: start event plus `maxResults` times $0.002.
- `maxResults` accepts 1 to 500 and defaults to 50 in the Actor input schema; this starter defaults to 10 so a first run stays cheap. The public feed holds about 50 launches, so a run returns at most about 50 rows.
- Results are a snapshot from the moment the run reads the Product Hunt feed. Schedule the Actor in Apify for fresh data.

## FAQ

**How do I scrape Product Hunt launches with Python?**

Export a free Apify API token as `APIFY_TOKEN`, then run `python3 python/fetch_producthunt.py --mode trending --max-results 10`. The script calls the Product Hunt Scraper Actor through the Apify API and prints one JSON row per launch with name, tagline, hunter, launch time, Product Hunt URL, product id and trending score. No Product Hunt login or browser is needed.

**Do I need a Product Hunt API key?**

No. The Actor reads Product Hunt's public Atom feed at `https://www.producthunt.com/feed`, so it works without a Product Hunt developer token or OAuth login. You only need an Apify API token.

**Does the scraper return upvotes and comments?**

No. The public feed does not expose engagement counts, so `upvotes`, `comments_count`, `reviews_count`, `reviews_rating`, `topics`, `maker_names`, `thumbnail` and `featured` come back with default or empty values. The reliably populated fields are name, tagline, Product Hunt URL, product id, hunter, launch date, trending score and scrape timestamp.

**How much does a run cost?**

On the Free Apify plan each result costs $0.002 ($2.00 per 1,000 results) plus a $0.00005 run start. Higher Apify plans pay from $0.0014 per result ($1.40 per 1,000) and the Store page lists from $1.60 per 1,000. Use `--max-charge` to cap a run and `--dry-run` to inspect the request before spending anything.

**What is the difference between trending, daily, search and topic modes?**

`trending` and `daily` both read the current live feed; `daily` accepts a `--date` value for schema compatibility. `search` filters the feed by keyword against name and tagline, and returns the full feed if nothing matches. `topic` sends the topic slug as the feed category parameter.

**Can I export the launches to CSV?**

Yes. Pass `--csv launches.csv` to either client. The CSV has one row per launch with the derived `product_slug`, `launch_date_utc` and `launch_age_hours` columns added, and arrays are joined with `; `.

**Can I run it on a schedule or from a workflow?**

Yes. Schedule the Actor in Apify, call the documented Apify API endpoint from your own service, or wrap the Python and Node.js scripts in cron, n8n, Make or Zapier. Both scripts have no third-party dependencies and exit non-zero on input or API errors.

**Is scraping Product Hunt legal?**

The Actor reads Product Hunt's publicly available feed. You are responsible for following Product Hunt's terms, applicable laws and data rules when you store or republish the output. This project is independent and is not affiliated with or endorsed by Product Hunt.

## Related links

- [Product Hunt Scraper on Apify Store](https://apify.com/benthepythondev/producthunt-scraper)
- [Actor OpenAPI definition](https://apify.com/benthepythondev/producthunt-scraper/api/openapi)
- [Actor API documentation page](https://apify.com/benthepythondev/producthunt-scraper.md)
- [Apify API token and integrations](https://console.apify.com/settings/integrations)
- [Apify run-sync-get-dataset-items API](https://docs.apify.com/api/v2)
- [Other Apify Actors by benthepythondev](https://apify.com/benthepythondev)
- [Product Hunt public feed](https://www.producthunt.com/feed)

## Development

```bash
python3 -m unittest discover -s tests -p 'test_*.py'
```

The tests call no external API. Live checks use `APIFY_TOKEN`, and `--dry-run` never reads it. MIT licensed.
