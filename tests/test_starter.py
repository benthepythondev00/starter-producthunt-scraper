import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

import fetch_producthunt  # noqa: E402

SAMPLE_ROW = {
    "name": "Stoic Browser",
    "tagline": "Browser where each agent gets its own signed-in workspace",
    "url": "",
    "product_hunt_url": "https://www.producthunt.com/products/stoic-browser",
    "description": None,
    "upvotes": 0,
    "comments_count": 0,
    "reviews_count": 0,
    "reviews_rating": None,
    "topics": [],
    "thumbnail": None,
    "maker_names": [],
    "hunter_name": "Khoa Nguyen",
    "featured": False,
    "launch_date": "2026-12-14T22:15:00-08:00",
    "product_id": "1362421",
    "trending_score": 100,
    "scraped_at": "2026-12-16T01:33:40.816527",
}


class ProductHuntStarterTests(unittest.TestCase):
    def test_build_input_defaults_and_clamps(self) -> None:
        payload = fetch_producthunt.build_input()
        self.assertEqual(payload["scrapeMode"], "trending")
        self.assertEqual(payload["maxResults"], 10)
        self.assertNotIn("searchQuery", payload)
        self.assertNotIn("topic", payload)
        self.assertNotIn("date", payload)

        payload = fetch_producthunt.build_input(mode="search", search_query="  AI  ", max_results=5000)
        self.assertEqual(payload["scrapeMode"], "search")
        self.assertEqual(payload["searchQuery"], "AI")
        self.assertEqual(payload["maxResults"], 500)

        payload = fetch_producthunt.build_input(mode="daily", date="2026-12-16", max_results=0)
        self.assertEqual(payload["date"], "2026-12-16")
        self.assertEqual(payload["maxResults"], 1)

        payload = fetch_producthunt.build_input(mode="topic", topic="developer-tools")
        self.assertEqual(payload["topic"], "developer-tools")

    def test_build_input_validates_fields(self) -> None:
        with self.assertRaises(ValueError):
            fetch_producthunt.build_input(mode="search")
        with self.assertRaises(ValueError):
            fetch_producthunt.build_input(mode="topic")
        with self.assertRaises(ValueError):
            fetch_producthunt.build_input(mode="invalid")
        with self.assertRaises(ValueError):
            fetch_producthunt.build_input(mode="daily", date="16-12-2026")
        with self.assertRaises(ValueError):
            fetch_producthunt.build_input(mode="search", search_query="x" * 201)

    def test_estimate_cap_and_run_url(self) -> None:
        payload = fetch_producthunt.build_input(max_results=10)
        self.assertAlmostEqual(fetch_producthunt.estimate_cap(payload), 0.02005, places=6)
        payload = fetch_producthunt.build_input(max_results=3)
        self.assertAlmostEqual(fetch_producthunt.estimate_cap(payload, memory_mb=2048), 0.0061, places=6)
        url = fetch_producthunt.build_run_url(max_charge_usd=0.02005, memory_mb=1024)
        self.assertIn("/acts/benthepythondev~producthunt-scraper/run-sync-get-dataset-items?", url)
        self.assertIn("maxTotalChargeUsd=0.02005", url)
        self.assertIn("memory=1024", url)

    def test_normalize_adds_derived_fields(self) -> None:
        normal = fetch_producthunt.normalize_row(SAMPLE_ROW)
        self.assertEqual(normal["product_slug"], "stoic-browser")
        self.assertEqual(normal["launch_date_utc"], "2026-12-15T06:15:00Z")
        self.assertEqual(normal["launch_age_hours"], 19.3)
        self.assertEqual(normal["name"], "Stoic Browser")
        self.assertEqual(normal["trending_score"], 100)

    def test_derived_fields_handle_missing_and_post_urls(self) -> None:
        post = dict(SAMPLE_ROW, product_hunt_url="https://www.producthunt.com/posts/acme-ai")
        self.assertEqual(fetch_producthunt.normalize_row(post)["product_slug"], "acme-ai")
        missing = fetch_producthunt.normalize_row({"name": "No URL"})
        self.assertIsNone(missing["product_slug"])
        self.assertIsNone(missing["launch_date_utc"])
        self.assertIsNone(missing["launch_age_hours"])
        bad = fetch_producthunt.normalize_row({"launch_date": "not-a-date", "scraped_at": "also-bad"})
        self.assertIsNone(bad["launch_date_utc"])
        self.assertIsNone(bad["launch_age_hours"])

    def test_csv_output_keeps_all_columns(self) -> None:
        row = dict(SAMPLE_ROW, topics=["AI", "Developer Tools"], maker_names=["Alice", "Bob"])
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "launches.csv"
            fetch_producthunt.write_csv([row], str(path))
            with path.open(encoding="utf-8") as handle:
                rows = list(csv.DictReader(handle))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["product_slug"], "stoic-browser")
        self.assertEqual(rows[0]["launch_date_utc"], "2026-12-15T06:15:00Z")
        self.assertEqual(rows[0]["launch_age_hours"], "19.3")
        self.assertEqual(rows[0]["topics"], "AI; Developer Tools")
        self.assertEqual(rows[0]["maker_names"], "Alice; Bob")

    def test_python_cli_dry_run(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(ROOT / "python" / "fetch_producthunt.py"), "--dry-run"],
            capture_output=True, text=True, check=True,
        )
        preview = json.loads(proc.stdout)
        self.assertEqual(preview["input"]["scrapeMode"], "trending")
        self.assertEqual(preview["input"]["maxResults"], 10)
        self.assertAlmostEqual(preview["max_total_charge_usd"], 0.02005, places=6)
        self.assertIn("maxTotalChargeUsd=0.02005", preview["url"])
        self.assertIn("memory=1024", preview["url"])

        search = subprocess.run(
            [
                sys.executable,
                str(ROOT / "python" / "fetch_producthunt.py"),
                "--mode", "search",
                "--query", "AI",
                "--max-results", "25",
                "--max-charge", "0.25",
                "--dry-run",
            ],
            capture_output=True, text=True, check=True,
        )
        preview = json.loads(search.stdout)
        self.assertEqual(preview["input"]["searchQuery"], "AI")
        self.assertEqual(preview["input"]["maxResults"], 25)
        self.assertIn("maxTotalChargeUsd=0.25000", preview["url"])

    def test_node_cli_dry_run(self) -> None:
        proc = subprocess.run(
            [
                "node",
                str(ROOT / "node" / "fetch_producthunt.mjs"),
                "--mode", "topic",
                "--topic", "developer-tools",
                "--max-results", "10",
                "--max-charge", "0.15",
                "--dry-run",
            ],
            capture_output=True, text=True, check=True,
        )
        preview = json.loads(proc.stdout)
        self.assertEqual(preview["input"]["topic"], "developer-tools")
        self.assertEqual(preview["input"]["maxResults"], 10)
        self.assertIn("maxTotalChargeUsd=0.15000", preview["url"])
        self.assertIn("memory=1024", preview["url"])

    def test_node_helpers(self) -> None:
        proc = subprocess.run(
            [
                "node", "--input-type=module", "-e",
                f"import {{toCsv, flattenRow}} from {json.dumps(str(ROOT / 'node' / 'fetch_producthunt.mjs'))};"
                f"const row = {json.dumps(SAMPLE_ROW, ensure_ascii=False)}; console.log(JSON.stringify({{flat: flattenRow(row), csv: toCsv([row])}}));",
            ],
            capture_output=True, text=True, check=True, cwd=str(ROOT),
        )
        result = json.loads(proc.stdout)
        self.assertEqual(result["flat"]["product_slug"], "stoic-browser")
        self.assertEqual(result["flat"]["launch_date_utc"], "2026-12-15T06:15:00Z")
        self.assertEqual(result["flat"]["launch_age_hours"], 19.3)
        self.assertIn("Stoic Browser", result["csv"])

    def test_bundle_integrity(self) -> None:
        sample_input = json.loads((ROOT / "examples" / "sample-input.json").read_text(encoding="utf-8"))
        sample_output = json.loads((ROOT / "examples" / "sample-output.json").read_text(encoding="utf-8"))
        self.assertEqual(len(sample_output), 2)
        self.assertEqual(sample_input["scrapeMode"], "trending")
        self.assertEqual(sample_input["maxResults"], 2)
        product = "https://apify.com/benthepythondev/producthunt-scraper"
        for rel in ("README.md", "llms.txt", "skills/producthunt-scraper-starter/SKILL.md"):
            text = (ROOT / rel).read_text(encoding="utf-8")
            self.assertIn(product, text, rel)
        skill = (ROOT / "skills" / "producthunt-scraper-starter" / "SKILL.md").read_text(encoding="utf-8")
        self.assertTrue(skill.startswith("---\nname: producthunt-scraper-starter\n"), "SKILL.md frontmatter")
        for path in ROOT.rglob("*"):
            if not path.is_file() or ".git" in path.parts or "__pycache__" in path.parts or path.suffix in {".png", ".jpg", ".webp", ".pyc"}:
                continue
            if path.name == "test_starter.py":
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
            if "schema" in path.parts:
                continue
            self.assertNotIn("\u2014", text, str(path))
            self.assertNotIn("\u2013", text, str(path))
            lowered = text.lower()
            for bad in ("stripe.com", "gumroad.com", "rapidapi.com", "whop.com", "listingrail.com"):
                self.assertNotIn(bad, lowered, f"{bad} in {path}")


if __name__ == "__main__":
    unittest.main()
