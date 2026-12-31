"""Validate the case bank and prove link discovery cannot fetch design assets."""
from copy import deepcopy
import gzip
from hashlib import sha256
import json
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from scripts.catalog_schematic_sources import html_index
from scripts.check_schematic_test_cases import validate
from scripts.check_windfisch_cv import parse_legacy

ROOT = Path(__file__).resolve().parents[1]


class SchematicTestBank(TestCase):
    def setUp(self):
        self.catalog = json.loads((ROOT / "database/schematic-test-cases.json").read_bytes())
        registry = json.loads((ROOT / "database/schematic-sources.json").read_bytes())
        self.sources = registry["sources"]
        self.ids = {entry["id"] for entry in self.sources}

    def test_every_registered_source_has_a_case(self):
        rows = validate(self.catalog, self.ids)
        self.assertEqual({row["source_id"] for row in rows}, self.ids)

    def test_rejects_unknown_source_duplicate_and_bad_hash(self):
        for key, value in (("source_id", "not-registered"), ("id", self.catalog["cases"][1]["id"])):
            variant = deepcopy(self.catalog)
            variant["cases"][0][key] = value
            with self.assertRaises(ValueError):
                validate(variant, self.ids)
        variant = deepcopy(self.catalog)
        variant["cases"][0]["assets"][0]["sha256"] = "unknown"
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            validate(variant, self.ids)

    def test_exploratory_sources_are_opt_in_and_dc_is_not_dsp_qualification(self):
        extra = json.loads((ROOT / "database/exploratory-schematic-cases.json").read_bytes())
        ids = {source["id"] for source in extra["sources"]}
        self.assertFalse(ids & self.ids)
        cases = validate(extra, ids)
        for case in cases:
            if case["id"] == "codex-5f1-chart":
                self.assertEqual(case["state"], "observed_dc")
                report = json.loads((ROOT / case["repo_evidence"][0]).read_bytes())
                self.assertIn("no hardware measurement, AC or DSP", report["scope"])
                self.assertEqual(len(report["probes"]), 7)
                self.assertTrue(all(row["nominal_pass"] for row in report["probes"].values()))
                self.assertFalse(report["probes"]["bp3"]["mutant_pass"])
                self.assertLess(report["bp3_mutant_minus_nominal_v"], 0)
            elif case["id"] == "windfisch-vco-heldout":
                self.assertEqual(case["state"], "observed_measurement")
                report = json.loads((ROOT / case["repo_evidence"][0]).read_bytes())
                self.assertIn("no matched circuit simulation or DSP", report["scope"])
                self.assertEqual(sorted(row["holdout_count"] for row in report["runs"].values()), [520, 523])
                for row in report["runs"].values():
                    self.assertTrue(row["near_positive_1v_per_oct"])
                    self.assertFalse(row["inverted_cv_pass"])
            else:
                self.assertEqual(case["state"], "planned")
            self.assertTrue(case["positive_probe"])
            self.assertTrue(case["falsifier"])

    def test_windfisch_legacy_parser_does_not_salvage_bad_rows(self):
        self.assertEqual(parse_legacy(b"1000 200 10000\n")[0][0], 0.5)
        for blob in (b"1 10 1000 2 10 1000", b"1 10 1000\n1 20 2000", b"4096 10 1000", b"1 10 0"):
            with self.assertRaises(ValueError):
                parse_legacy(blob)

    def test_discovery_snapshot_covers_all_registered_sources(self):
        directory = ROOT / "database/discovery"
        zipped = (directory / "2026-12-23.json.gz").read_bytes()
        summary = json.loads((directory / "2026-12-23-summary.json").read_bytes())
        self.assertEqual(sha256(zipped).hexdigest(), summary["snapshot_sha256"])
        snapshot = json.loads(gzip.decompress(zipped))
        historical = {entry["id"] for entry in self.sources
                      if entry.get("registered_on", "2026-12-23") <= snapshot["observed_date"]}
        self.assertEqual({entry["source_id"] for entry in snapshot["sources"]}, historical)
        self.assertTrue(all(entry.get("prior_evidence") for entry in self.sources if entry["id"] not in historical))
        for src in snapshot["sources"]:
            self.assertNotEqual(src["mode"], "blocked")
            if src["mode"] == "github_tree_metadata":
                self.assertFalse(src["truncated"])
                self.assertTrue(src["revision"])
            else:
                self.assertTrue(src["pages"])

    def test_discovery_stays_public_and_does_not_fetch_linked_assets(self):
        origin = "https://example.test"
        pages = {
            origin + "/robots.txt": b"User-agent: *\nDisallow: /private/",
            origin + "/index.html": (
                b'<a href="/module/index.html#section">Module</a>'
                b'<a href="/private/x.html">Private</a>'
                b'<a href="/manual.pdf">PDF</a><a href="/audio.wav">audio</a>'
                b'<a href="https://outside.test/read.html">External</a>'
            ),
            origin + "/module/index.html": b'<img src="/board.jpg" alt="Board">',
        }

        def fake_fetch(opener, url):
            self.assertIn(url, pages, f"Unexpected fetch: {url}")
            return url, "text/html", pages[url]

        with patch("scripts.catalog_schematic_sources.fetch", side_effect=fake_fetch):
            result = html_index({"id": "barton", "url": origin+"/index.html"}, 1, 4, 20)
        self.assertEqual(result["pages"], [origin+"/index.html", origin+"/module/index.html"])
        self.assertEqual({x["kind"] for x in result["assets"]}, {"pdf", "image"})
        self.assertEqual(result["failures"], [{"url": origin+"/private/x.html", "reason": "robots disallow"}])
