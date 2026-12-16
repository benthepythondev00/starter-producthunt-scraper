# Product Hunt Scraper starter: research and verification notes

Checked on 2026-12-16 against the live Apify Store API, the live actor builds and a real actor run.

## Product facts

- Actor: `benthepythondev/producthunt-scraper` (id `tmc6WDXGuL1aWXXSf`), page https://apify.com/benthepythondev/producthunt-scraper
- Live title: "🚀 Product Hunt Scraper - Daily & Trending Launches"
- Build checked: `JFqy6ghlRYSV2xDHn` (build 1.0.10, tag latest, status SUCCEEDED)
- Sample run: `Jrx89RRsftiyV1eKi` on 2026-12-16, dataset `JuyPEO1dgychyvRVf`, status SUCCEEDED, build 1.0.10, 5 rows
- Input schema: `scrapeMode` (trending, daily, search, topic), `searchQuery`, `topic`, `date` (YYYY-MM-DD), `maxResults` (1 to 500, default 50)
- Output: one row per launch with 18 keys. Reliably populated: `name`, `tagline`, `product_hunt_url`, `product_id`, `hunter_name`, `launch_date`, `trending_score`, `scraped_at`. The public Atom feed does not expose upvotes, comments, reviews, topics or makers, so those fields return defaults.
- Source: Product Hunt public Atom feed at https://www.producthunt.com/feed (HTTP 200 on 2026-12-16).

### Live pricing (pay per event, per plan)

| Event | Free | Bronze | Silver | Gold | Platinum | Diamond |
| --- | --- | --- | --- | --- | --- | --- |
| `apify-actor-start` | $0.00005 | $0.000045 | $0.0000425 | $0.00004 | $0.0000375 | $0.000035 |
| `apify-default-dataset-item` | $0.002 | $0.0018 | $0.0017 | $0.0016 | $0.0015 | $0.0014 |

The Free plan price is $2.00 per 1,000 results. The Gold plan price is $1.60 per 1,000 results.

## Competitor store listings (Apify Store API, 2026-12-16)

| Actor | Developer | Free price per result | Top plan price | Users (30 days) | Total users | Rating |
| --- | --- | --- | --- | --- | --- | --- |
| https://apify.com/maximedupre/product-hunt-scraper | maximedupre | $0.0034 ($3.40/1k) plus add-ons: public email $0.0018, comments $0.0072, reviews $0.0072, launch history $0.002, team $0.002, built-with $0.002 | Event prices are flat across plans | 185 | 1,277 | 4.3 from 5 reviews |
| https://apify.com/memo23/producthunt-scraper | memo23 | $0.0008 ($0.80/1k) plus additional data $0.001, contact email $0.05 each, start $0.00005 | Gold $0.00064 ($0.64/1k) | 129 | 907 | 5.0 from 1 review |
| https://apify.com/parseforge/producthunt-scraper | parseforge | $0.03199 ($31.99/1k) plus product profile $0.01, comments $0.008, reviews $0.008, start $0.02 | Gold $0.02399 ($23.99/1k) | 69 | 596 | 0 reviews |
| https://apify.com/muzafferkadir/product-hunt-leaderboard | muzafferkadir | $0.006 ($6.00/1k), start $0.07, email $0.0025 | Flat | 55 | 534 | 5.0 from 3 reviews |
| https://apify.com/danpoletaev/product-hunt-scraper | danpoletaev | FREE | FREE | 12 | 893 | 1.0 from 2 reviews |
| https://apify.com/benthepythondev/producthunt-scraper | benthepythondev | $0.002 ($2.00/1k), start $0.00005 | Gold $0.0016 ($1.60/1k) | 1 | 2 | 0 reviews |

All six actors except danpoletaev's free actor are pay per event. The Store API does not expose a reviews endpoint; review text below was read from the rendered public reviews page.

## Voice of the customer

Reviews on the top competitor's public reviews page (https://apify.com/maximedupre/product-hunt-scraper/reviews):

- "Great scraper, but it does not scrape links to videos." (kentich, 3 stars, 7 months ago; the developer replied that video URLs were added)
- "Memory issues but its pretty good" (successful_fergusonite, 2 months ago)
- "this is the exact what i was find cheapest and best for scrap product hunt i just scrap 11000 rows from product hunt" (kelish, 6 months ago)
- "Great plugin, it does the job well. However, the support I got from Maxime is exceptional." (Yop, 9 months ago)

Buyers value cheap per-row pricing and clean launches. Feature gaps people mention are video links, memory stability and add-on costs that climb when they need comments or reviews.

## Why a starter for this actor

- Search demand exists on PyPI and GitHub: `product-hunt-daily-launches-scraper` (https://pypi.org/project/product-hunt-daily-launches-scraper/) is a Python client for another Apify Product Hunt actor, and Product Hunt MCP servers appear on PyPI. Developers look for a runnable Python or Node entry point.
- The top competitor charges $3.40 per 1,000 products plus add-ons for comments and reviews. Our actor starts at $2.00 per 1,000 on Free ($1.60 on Gold) and keeps a single result event.
- Our actor has no runnable starter repository. This starter makes the first successful output one command: export an Apify token, run one Python or Node.js file, get rows.
- The starter is MIT-licensed, links only Apify-native docs and the Product Hunt feed, and adds a `SKILL.md` so coding agents can discover the repository.

## What the starter adds beyond the raw Actor

| Derived field | Rule |
| --- | --- |
| `product_slug` | Path segment parsed from `product_hunt_url`, for example `stoic-browser` |
| `launch_date_utc` | `launch_date` converted to an ISO 8601 UTC timestamp |
| `launch_age_hours` | Hours between `launch_date` and `scraped_at`, rounded to one decimal place |

The CLI also computes a worst-case Free-plan `maxTotalChargeUsd` cap from `maxResults`, sets `memory=1024` so the start event is one event, and supports JSON and flat CSV output.

## Verified commands

```bash
python3 -m unittest discover -s tests -p 'test_*.py'
python3 python/fetch_producthunt.py --mode trending --max-results 10 --dry-run
node node/fetch_producthunt.mjs --mode trending --max-results 10 --dry-run
```

## Sources

- https://apify.com/benthepythondev/producthunt-scraper
- https://apify.com/benthepythondev/producthunt-scraper.md
- https://apify.com/benthepythondev/producthunt-scraper/api/openapi
- https://apify.com/store?search=product+hunt
- https://apify.com/maximedupre/product-hunt-scraper
- https://apify.com/maximedupre/product-hunt-scraper/reviews
- https://apify.com/memo23/producthunt-scraper
- https://apify.com/parseforge/producthunt-scraper
- https://apify.com/muzafferkadir/product-hunt-leaderboard
- https://pypi.org/project/product-hunt-daily-launches-scraper/
- https://www.producthunt.com/feed
- https://docs.apify.com/platform/actors/monetize/pay-per-event
