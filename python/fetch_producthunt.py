#!/usr/bin/env python3
"""Zero-dependency CLI starter for the Product Hunt Scraper Apify Actor.

Usage:
    export APIFY_TOKEN="apify_api_..."
    python3 python/fetch_producthunt.py --mode trending --max-results 10
    python3 python/fetch_producthunt.py --mode search --query "AI" --csv launches.csv
    python3 python/fetch_producthunt.py --dry-run
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import os
import re
import sys
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlparse
from urllib.request import Request, urlopen

ACTOR_ID = "benthepythondev~producthunt-scraper"
API_BASE = "https://api.apify.com/v2"
PRODUCT_URL = "https://apify.com/benthepythondev/producthunt-scraper"
TOKEN_URL = "https://console.apify.com/settings/integrations"
MAX_RESULTS = 500
DEFAULT_MEMORY_MB = 1024
START_EVENT_USD = 0.00005
RESULT_EVENT_USD = 0.002
MODES = ("trending", "daily", "search", "topic")
DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")

CSV_COLUMNS = [
    "name",
    "tagline",
    "product_hunt_url",
    "product_slug",
    "product_id",
    "hunter_name",
    "launch_date",
    "launch_date_utc",
    "launch_age_hours",
    "trending_score",
    "scraped_at",
    "url",
    "description",
    "upvotes",
    "comments_count",
    "reviews_count",
    "reviews_rating",
    "topics",
    "thumbnail",
    "maker_names",
    "featured",
]


def _clean_text(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def build_input(
    mode: str = "trending",
    search_query: Optional[str] = None,
    topic: Optional[str] = None,
    date: Optional[str] = None,
    max_results: int = 10,
) -> Dict[str, Any]:
    """Build the Actor input object, keeping only values the input schema accepts."""
    clean_mode = (_clean_text(mode) or "trending").lower()
    if clean_mode not in MODES:
        raise ValueError(f"mode must be one of: {', '.join(MODES)}")
    payload: Dict[str, Any] = {"scrapeMode": clean_mode}
    query = _clean_text(search_query)
    topic_slug = _clean_text(topic)
    day = _clean_text(date)
    if clean_mode == "search":
        if not query:
            raise ValueError("search mode requires --query")
        if len(query) > 200:
            raise ValueError("query must be at most 200 characters")
        payload["searchQuery"] = query
    elif clean_mode == "topic":
        if not topic_slug:
            raise ValueError("topic mode requires --topic")
        if len(topic_slug) > 100:
            raise ValueError("topic must be at most 100 characters")
        payload["topic"] = topic_slug
    elif clean_mode == "daily" and day:
        if not DATE_PATTERN.match(day):
            raise ValueError("date must use YYYY-MM-DD")
        payload["date"] = day
    payload["maxResults"] = max(1, min(MAX_RESULTS, int(max_results)))
    return payload


def estimate_cap(actor_input: Dict[str, Any], memory_mb: int = DEFAULT_MEMORY_MB) -> float:
    """Worst-case Free-plan charge: start event plus every requested row."""
    max_rows = max(0, int(actor_input.get("maxResults", 0)))
    start_events = max(1, math.ceil(int(memory_mb) / 1024))
    return round(start_events * START_EVENT_USD + max_rows * RESULT_EVENT_USD, 6)


def build_run_url(
    max_charge_usd: Optional[float] = None,
    timeout_secs: Optional[int] = None,
    memory_mb: Optional[int] = None,
    api_base: str = API_BASE,
) -> str:
    params: Dict[str, Any] = {}
    if max_charge_usd is not None:
        params["maxTotalChargeUsd"] = f"{float(max_charge_usd):.5f}"
    if timeout_secs is not None:
        params["timeout"] = int(timeout_secs)
    if memory_mb is not None:
        params["memory"] = int(memory_mb)
    query = f"?{urlencode(params)}" if params else ""
    return f"{api_base}/acts/{ACTOR_ID}/run-sync-get-dataset-items{query}"


def _parse_iso(value: Any) -> Optional[datetime]:
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def product_slug(row: Dict[str, Any]) -> Optional[str]:
    """Extract the Product Hunt product or post slug from product_hunt_url."""
    url = row.get("product_hunt_url")
    if not isinstance(url, str) or not url.strip():
        return None
    segments = [part for part in urlparse(url).path.split("/") if part]
    if not segments:
        return None
    if segments[0] in ("products", "posts") and len(segments) > 1:
        return segments[1]
    return segments[-1]


def launch_date_utc(row: Dict[str, Any]) -> Optional[str]:
    """Convert launch_date to an ISO 8601 UTC timestamp."""
    parsed = _parse_iso(row.get("launch_date"))
    if parsed is None:
        return None
    return parsed.strftime("%Y-%m-%dT%H:%M:%SZ")


def launch_age_hours(row: Dict[str, Any]) -> Optional[float]:
    """Hours between the launch timestamp and the Actor scrape timestamp."""
    launched = _parse_iso(row.get("launch_date"))
    scraped = _parse_iso(row.get("scraped_at"))
    if launched is None or scraped is None:
        return None
    return round((scraped - launched).total_seconds() / 3600.0, 1)


def normalize_row(row: Dict[str, Any]) -> Dict[str, Any]:
    """Keep every Actor field and add three derived fields for comparison and export."""
    out = dict(row)
    out["product_slug"] = product_slug(out)
    out["launch_date_utc"] = launch_date_utc(out)
    out["launch_age_hours"] = launch_age_hours(out)
    return out


def flatten_row(row: Dict[str, Any]) -> Dict[str, Any]:
    normal = normalize_row(row)
    flat: Dict[str, Any] = {}
    for column in CSV_COLUMNS:
        value = normal.get(column)
        if isinstance(value, list):
            value = "; ".join(str(item) for item in value)
        flat[column] = value
    return flat


def write_csv(rows: List[Dict[str, Any]], path: str) -> None:
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        for row in rows:
            writer.writerow(flatten_row(row))


def fetch(
    actor_input: Dict[str, Any],
    token: str,
    max_charge_usd: Optional[float] = None,
    timeout_secs: Optional[int] = None,
    memory_mb: Optional[int] = None,
) -> List[Dict[str, Any]]:
    url = build_run_url(
        max_charge_usd=max_charge_usd,
        timeout_secs=timeout_secs,
        memory_mb=memory_mb,
    )
    body = json.dumps(actor_input).encode("utf-8")
    request = Request(
        url,
        data=body,
        method="POST",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "starter-producthunt-scraper/1.0",
            "X-IE-Probe": "1",
        },
    )
    try:
        with urlopen(request, timeout=600) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:500]
        raise RuntimeError(f"Apify API returned HTTP {exc.code}: {detail}") from exc
    except URLError as exc:
        raise RuntimeError(f"Could not reach the Apify API: {exc.reason}") from exc
    if not isinstance(payload, list):
        raise RuntimeError(f"Unexpected response from the Apify API: {str(payload)[:500]}")
    return payload


def summarize(rows: List[Dict[str, Any]]) -> str:
    if not rows:
        return "0 Product Hunt launches returned"
    return f"{len(rows)} Product Hunt launch(es) returned"


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Fetch Product Hunt launches with the Product Hunt Scraper Apify Actor.",
        epilog=f"Actor page: {PRODUCT_URL}",
    )
    parser.add_argument("--mode", default="trending", choices=list(MODES), help="Scrape mode: trending, daily, search or topic (default: trending)")
    parser.add_argument("--query", default=None, help="Keyword matched against product name or tagline (required for search mode)")
    parser.add_argument("--topic", default=None, help="Priority topic slug such as artificial-intelligence (required for topic mode)")
    parser.add_argument("--date", default=None, help="Launch date in YYYY-MM-DD format (daily mode)")
    parser.add_argument("--max-results", type=int, default=10, help="Maximum launches to return (1-500, default 10)")
    parser.add_argument("--max-charge", type=float, default=None, help="Apify maxTotalChargeUsd cap; defaults to the computed worst case")
    parser.add_argument("--timeout", type=int, default=None, help="Apify run timeout in seconds")
    parser.add_argument("--memory", type=int, default=DEFAULT_MEMORY_MB, help="Apify run memory in MB (minimum 1024, default 1024)")
    parser.add_argument("--token", default=None, help="Apify token (default: APIFY_TOKEN environment variable)")
    parser.add_argument("--output", default=None, help="Write the full JSON rows to this file")
    parser.add_argument("--csv", dest="csv_path", default=None, help="Write a flat CSV to this file")
    parser.add_argument("--dry-run", action="store_true", help="Print the request without calling Apify")
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    if args.memory < 1024:
        print("Input error: --memory must be at least 1024", file=sys.stderr)
        return 2
    try:
        payload = build_input(
            mode=args.mode,
            search_query=args.query,
            topic=args.topic,
            date=args.date,
            max_results=args.max_results,
        )
    except ValueError as exc:
        print(f"Input error: {exc}", file=sys.stderr)
        return 2
    computed_cap = estimate_cap(payload, args.memory)
    cap = args.max_charge if args.max_charge is not None else computed_cap
    if cap <= 0:
        print("Input error: --max-charge must be greater than 0", file=sys.stderr)
        return 2
    url = build_run_url(max_charge_usd=cap, timeout_secs=args.timeout, memory_mb=args.memory)
    if args.dry_run:
        print(json.dumps({
            "url": url,
            "input": payload,
            "max_total_charge_usd": cap,
            "estimated_max_charge_usd": computed_cap,
        }, indent=2))
        return 0
    token = args.token or os.environ.get("APIFY_TOKEN", "")
    if not token:
        print(f"Missing APIFY_TOKEN. Get a free token at {TOKEN_URL} and export APIFY_TOKEN.", file=sys.stderr)
        return 2
    try:
        rows = fetch(
            payload,
            token,
            max_charge_usd=cap,
            timeout_secs=args.timeout,
            memory_mb=args.memory,
        )
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    normalized = [normalize_row(row) for row in rows]
    if args.output:
        with open(args.output, "w", encoding="utf-8") as handle:
            json.dump(normalized, handle, indent=2, ensure_ascii=False)
            handle.write("\n")
    if args.csv_path:
        write_csv(normalized, args.csv_path)
    if args.output or args.csv_path:
        print(summarize(normalized), file=sys.stderr)
        if args.output:
            print(f"JSON: {args.output}", file=sys.stderr)
        if args.csv_path:
            print(f"CSV: {args.csv_path}", file=sys.stderr)
    else:
        print(json.dumps(normalized, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
