import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from scripts import check_bmc076_intake as source


class Intake(TestCase):
    def test_original_conflicts(self):
        r = json.loads(Path("database/source-revision-audits/bmc076-intake-1178.json").read_text())
        self.assertEqual(r["source_sha256"], source.HASHES)
        self.assertEqual([x["http"] for x in r["routes"].values()], [422, 200, 422])
        self.assertGreater(r["ideal_drawn_v"], 9*r["threshold_prose_v"])
        self.assertGreater(r["ideal_open_at_forced_12_v"], r["output_prose_v"])
        with TemporaryDirectory() as directory:
            Path(directory, "index.html").write_text("wrong")
            with self.assertRaises(ValueError):
                source.pinned(Path(directory))
