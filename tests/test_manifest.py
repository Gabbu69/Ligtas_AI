from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from urllib.parse import urlparse

from scripts.acquire_sources import acquire
from scripts.validate_manifest import validate_paths


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "data" / "sources" / "manifest.json"


class ManifestTests(unittest.TestCase):
    def test_manifest_passes_full_validator(self) -> None:
        self.assertEqual(validate_paths(), [])

    def test_manifest_has_curated_official_source_range(self) -> None:
        value = json.loads(MANIFEST.read_text(encoding="utf-8"))
        sources = value["sources"]
        self.assertGreaterEqual(len(sources), 25)
        self.assertLessEqual(len(sources), 50)
        self.assertEqual(len({source["id"] for source in sources}), len(sources))
        self.assertEqual(len({source["url"] for source in sources}), len(sources))
        for source in sources:
            host = urlparse(source["url"]).hostname
            self.assertTrue(host and (host == "gov.ph" or host.endswith(".gov.ph")))

    def test_pending_checksums_are_explicit_not_verified(self) -> None:
        sources = json.loads(MANIFEST.read_text(encoding="utf-8"))["sources"]
        self.assertTrue(any(source["checksum_status"] == "pending_acquisition" for source in sources))
        for source in sources:
            if source["sha256"] is None:
                self.assertFalse(source["checksum_status"].startswith("verified"))

    def test_acquisition_default_is_non_verifying_dry_run(self) -> None:
        manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as directory:
            raw_dir = Path(directory)
            verified, report = acquire(
                manifest,
                raw_dir,
                {"pdf"},
                None,
                per_file_bytes=1024,
                total_bytes=4096,
                timeout_seconds=1.0,
                execute=False,
            )
            self.assertEqual(report["mode"], "dry_run")
            self.assertEqual(report["summary"]["verified"], 0)
            self.assertTrue(all(entry["status"] == "planned" and entry["verified"] is False for entry in report["entries"]))
            self.assertEqual(list(raw_dir.iterdir()), [])
            self.assertTrue(all(source["sha256"] is None for source in verified["sources"]))


if __name__ == "__main__":
    unittest.main()
