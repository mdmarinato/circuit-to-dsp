"""Reproducible original source archive and actual extracted compiler."""
import io
import json
import subprocess
import tempfile
import zipfile
from hashlib import sha256
from pathlib import Path
from unittest import TestCase
from scripts.build_ideal_balanced_coupling_source import ROOT, TARGET, build, DIFF_LOADS


class IdealBalancedCouplingSourceTest(TestCase):
    def test_reproducible_source_only(self):
        raw = TARGET.read_bytes()
        self.assertEqual(raw, build())
        self.assertEqual(build(), build())
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            self.assertEqual(set(z.namelist()), {"README.md", "manifest.json",
                "verification/runtime-677.json", "verification/holdout-679.json",
                *(f"load-{int(load)}/Circuit.vult" for load in DIFF_LOADS)})
            manifest = json.loads(z.read("manifest.json"))
            self.assertEqual(manifest["independent_multitone_holdout_ohm"], [2000, 100000])
            self.assertFalse(manifest["whole_circuit_DSP_qualified"])
            self.assertFalse(manifest["compiled_binary_included"])
            for name, info in manifest["members"].items():
                b = z.read(name)
                self.assertEqual(info, {"bytes": len(b), "sha256": sha256(b).hexdigest()})
            with tempfile.TemporaryDirectory() as tmp:
                for load in DIFF_LOADS:
                    p = Path(tmp) / "Circuit.vult"
                    p.write_bytes(z.read(f"load-{int(load)}/Circuit.vult"))
                    js = subprocess.check_output([ROOT/"node_modules/.bin/vultc", "-jscode", p],
                                                 text=True, timeout=30)
                    self.assertIn("this.Circuit_route_ret_1", js)
                    self.assertIn("this.Circuit_route_ret_0", js)

    def test_mutated_receipts_are_refused(self):
        for name in ("runtime-677","holdout-679"):
            with self.assertRaises(ValueError):
                build({name:b"{}"})
