#!/usr/bin/env node
// Zero-dependency Node.js 18+ CLI starter for the Product Hunt Scraper Apify Actor.
//
// Usage:
//   export APIFY_TOKEN="apify_api_..."
//   node node/fetch_producthunt.mjs --mode trending --max-results 10
//   node node/fetch_producthunt.mjs --mode search --query AI --csv launches.csv
//   node node/fetch_producthunt.mjs --dry-run

import { writeFile } from "node:fs/promises";

const ACTOR_ID = "benthepythondev~producthunt-scraper";
const API_BASE = "https://api.apify.com/v2";
const PRODUCT_URL = "https://apify.com/benthepythondev/producthunt-scraper";
const TOKEN_URL = "https://console.apify.com/settings/integrations";
const MAX_RESULTS = 500;
const DEFAULT_MEMORY_MB = 1024;
const START_EVENT_USD = 0.00005;
const RESULT_EVENT_USD = 0.002;
const MODES = new Set(["trending", "daily", "search", "topic"]);
const DATE_PATTERN = /^\d{4}-\d{2}-\d{2}$/;

export const CSV_COLUMNS = [
  "name", "tagline", "product_hunt_url", "product_slug", "product_id",
  "hunter_name", "launch_date", "launch_date_utc", "launch_age_hours",
  "trending_score", "scraped_at", "url", "description", "upvotes",
  "comments_count", "reviews_count", "reviews_rating", "topics", "thumbnail",
  "maker_names", "featured",
];

function cleanText(value) {
  if (value === null || value === undefined) return null;
  const text = String(value).trim();
  return text || null;
}

export function buildInput({
  mode = "trending",
  searchQuery = null,
  topic = null,
  date = null,
  maxResults = 10,
} = {}) {
  const cleanMode = (cleanText(mode) ?? "trending").toLowerCase();
  if (!MODES.has(cleanMode)) throw new Error("mode must be one of: trending, daily, search, topic");
  const payload = { scrapeMode: cleanMode };
  const query = cleanText(searchQuery);
  const topicSlug = cleanText(topic);
  const day = cleanText(date);
  if (cleanMode === "search") {
    if (!query) throw new Error("search mode requires --query");
    if (query.length > 200) throw new Error("query must be at most 200 characters");
    payload.searchQuery = query;
  } else if (cleanMode === "topic") {
    if (!topicSlug) throw new Error("topic mode requires --topic");
    if (topicSlug.length > 100) throw new Error("topic must be at most 100 characters");
    payload.topic = topicSlug;
  } else if (cleanMode === "daily" && day) {
    if (!DATE_PATTERN.test(day)) throw new Error("date must use YYYY-MM-DD");
    payload.date = day;
  }
  const parsedMax = Math.trunc(Number(maxResults));
  const cleanMax = Number.isFinite(parsedMax) ? parsedMax : 10;
  payload.maxResults = Math.max(1, Math.min(MAX_RESULTS, cleanMax));
  return payload;
}

export function estimateCap(actorInput, memoryMb = DEFAULT_MEMORY_MB) {
  const maxRows = Math.max(0, Number(actorInput.maxResults ?? 0));
  const startEvents = Math.max(1, Math.ceil(Number(memoryMb) / 1024));
  return Math.round((startEvents * START_EVENT_USD + maxRows * RESULT_EVENT_USD) * 1e6) / 1e6;
}

export function buildRunUrl({ maxChargeUsd = null, timeoutSecs = null, memoryMb = null } = {}) {
  const params = new URLSearchParams();
  if (maxChargeUsd !== null && maxChargeUsd !== undefined) {
    params.set("maxTotalChargeUsd", Number(maxChargeUsd).toFixed(5));
  }
  if (timeoutSecs !== null && timeoutSecs !== undefined) {
    params.set("timeout", String(Math.trunc(timeoutSecs)));
  }
  if (memoryMb !== null && memoryMb !== undefined) {
    params.set("memory", String(Math.trunc(memoryMb)));
  }
  const query = params.toString();
  return `${API_BASE}/acts/${ACTOR_ID}/run-sync-get-dataset-items${query ? `?${query}` : ""}`;
}

function parseIso(value) {
  if (typeof value !== "string" || !value.trim()) return null;
  const time = Date.parse(value.trim());
  if (!Number.isFinite(time)) return null;
  return new Date(time);
}

export function productSlug(row) {
  const url = row.product_hunt_url;
  if (typeof url !== "string" || !url.trim()) return null;
  let segments;
  try {
    segments = new URL(url).pathname.split("/").filter(Boolean);
  } catch {
    return null;
  }
  if (segments.length === 0) return null;
  if ((segments[0] === "products" || segments[0] === "posts") && segments.length > 1) return segments[1];
  return segments[segments.length - 1];
}

export function launchDateUtc(row) {
  const parsed = parseIso(row.launch_date);
  if (parsed === null) return null;
  return parsed.toISOString().replace(/\.\d{3}Z$/, "Z");
}

export function launchAgeHours(row) {
  const launched = parseIso(row.launch_date);
  const scraped = parseIso(row.scraped_at);
  if (launched === null || scraped === null) return null;
  return Math.round(((scraped.getTime() - launched.getTime()) / 3600000) * 10) / 10;
}

export function normalizeRow(row) {
  return {
    ...row,
    product_slug: productSlug(row),
    launch_date_utc: launchDateUtc(row),
    launch_age_hours: launchAgeHours(row),
  };
}

export function flattenRow(row) {
  const normal = normalizeRow(row);
  const flat = {};
  for (const column of CSV_COLUMNS) {
    const value = normal[column];
    flat[column] = Array.isArray(value) ? value.join("; ") : value ?? null;
  }
  return flat;
}

function csvCell(value) {
  if (value === null || value === undefined) return "";
  const text = String(value);
  return /[",\n\r]/.test(text) ? `"${text.replaceAll('"', '""')}"` : text;
}

export function toCsv(rows) {
  const lines = [CSV_COLUMNS.join(",")];
  for (const row of rows) {
    const flat = flattenRow(row);
    lines.push(CSV_COLUMNS.map((column) => csvCell(flat[column])).join(","));
  }
  return `${lines.join("\n")}\n`;
}

export async function fetchRows(actorInput, token, { maxChargeUsd = null, timeoutSecs = null, memoryMb = null } = {}) {
  const url = buildRunUrl({ maxChargeUsd, timeoutSecs, memoryMb });
  const response = await fetch(url, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${token}`,
      "Content-Type": "application/json",
      "User-Agent": "starter-producthunt-scraper/1.0",
      "X-IE-Probe": "1",
    },
    body: JSON.stringify(actorInput),
  });
  if (!response.ok) {
    const detail = (await response.text()).slice(0, 500);
    throw new Error(`Apify API returned HTTP ${response.status}: ${detail}`);
  }
  const payload = await response.json();
  if (!Array.isArray(payload)) throw new Error(`Unexpected response from the Apify API: ${JSON.stringify(payload).slice(0, 500)}`);
  return payload;
}

function summarize(rows) {
  if (rows.length === 0) return "0 Product Hunt launches returned";
  return `${rows.length} Product Hunt launch(es) returned`;
}

function parseArgs(argv) {
  const args = {
    mode: "trending", query: null, topic: null, date: null, maxResults: 10,
    maxCharge: null, timeout: null, memory: DEFAULT_MEMORY_MB, token: null,
    output: null, csv: null, dryRun: false,
  };
  for (let i = 0; i < argv.length; i += 1) {
    const flag = argv[i];
    const next = () => {
      if (i + 1 >= argv.length) throw new Error(`Missing value for ${flag}`);
      i += 1;
      return argv[i];
    };
    switch (flag) {
      case "--mode": args.mode = next(); break;
      case "--query": args.query = next(); break;
      case "--topic": args.topic = next(); break;
      case "--date": args.date = next(); break;
      case "--max-results": args.maxResults = Number(next()); break;
      case "--max-charge": args.maxCharge = Number(next()); break;
      case "--timeout": args.timeout = Number(next()); break;
      case "--memory": args.memory = Number(next()); break;
      case "--token": args.token = next(); break;
      case "--output": args.output = next(); break;
      case "--csv": args.csv = next(); break;
      case "--dry-run": args.dryRun = true; break;
      case "--help":
      case "-h": args.help = true; break;
      default: throw new Error(`Unknown option: ${flag}`);
    }
  }
  return args;
}

const HELP = `Fetch Product Hunt launches with the Product Hunt Scraper Apify Actor.

Options:
  --mode <mode>         trending, daily, search or topic (default trending)
  --query <text>        Keyword matched against product name or tagline (search mode)
  --topic <slug>        Priority topic slug such as artificial-intelligence (topic mode)
  --date <YYYY-MM-DD>   Launch date (daily mode)
  --max-results <n>     Maximum launches to return (1-500, default 10)
  --max-charge <usd>    Apify maxTotalChargeUsd cap; defaults to the computed worst case
  --timeout <secs>      Apify run timeout
  --memory <mb>         Apify memory in MB (minimum 1024, default 1024)
  --token <token>       Apify token (default APIFY_TOKEN environment variable)
  --output <file>       Write full JSON rows to a file
  --csv <file>          Write a flat CSV to a file
  --dry-run             Print the request without calling Apify

Actor page: ${PRODUCT_URL}
`;

export async function main(argv = process.argv.slice(2)) {
  let args;
  try {
    args = parseArgs(argv);
  } catch (error) {
    console.error(`Input error: ${error.message}`);
    return 2;
  }
  if (args.help) {
    console.log(HELP);
    return 0;
  }
  if (!Number.isFinite(args.memory) || args.memory < 1024) {
    console.error("Input error: --memory must be at least 1024");
    return 2;
  }
  let payload;
  try {
    payload = buildInput({
      mode: args.mode,
      searchQuery: args.query,
      topic: args.topic,
      date: args.date,
      maxResults: Number.isFinite(args.maxResults) ? args.maxResults : 10,
    });
  } catch (error) {
    console.error(`Input error: ${error.message}`);
    return 2;
  }
  const computedCap = estimateCap(payload, args.memory);
  const cap = args.maxCharge !== null ? args.maxCharge : computedCap;
  if (!Number.isFinite(cap) || cap <= 0) {
    console.error("Input error: --max-charge must be greater than 0");
    return 2;
  }
  const url = buildRunUrl({ maxChargeUsd: cap, timeoutSecs: args.timeout, memoryMb: args.memory });
  if (args.dryRun) {
    console.log(JSON.stringify({
      url,
      input: payload,
      max_total_charge_usd: cap,
      estimated_max_charge_usd: computedCap,
    }, null, 2));
    return 0;
  }
  const token = args.token ?? process.env.APIFY_TOKEN ?? "";
  if (!token) {
    console.error(`Missing APIFY_TOKEN. Get a free token at ${TOKEN_URL} and export APIFY_TOKEN.`);
    return 2;
  }
  let rows;
  try {
    rows = await fetchRows(payload, token, {
      maxChargeUsd: cap,
      timeoutSecs: args.timeout,
      memoryMb: args.memory,
    });
  } catch (error) {
    console.error(error.message);
    return 1;
  }
  const normalized = rows.map(normalizeRow);
  if (args.output) {
    await writeFile(args.output, `${JSON.stringify(normalized, null, 2)}\n`, "utf8");
  }
  if (args.csv) {
    await writeFile(args.csv, toCsv(normalized), "utf8");
  }
  if (args.output || args.csv) {
    console.error(summarize(normalized));
    if (args.output) console.error(`JSON: ${args.output}`);
    if (args.csv) console.error(`CSV: ${args.csv}`);
  } else {
    console.log(JSON.stringify(normalized, null, 2));
  }
  return 0;
}

if (import.meta.url === `file://${process.argv[1]}`) {
  main().then((code) => process.exit(code));
}
