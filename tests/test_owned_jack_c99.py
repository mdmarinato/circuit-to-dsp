"""Compile and verify the numeric-only C99 output from the strict jack CLI."""
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from test_authored_switched_jack_transient import trace

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "fixtures/owned-jack/loaded-contact.json"
RATE = 500000
CC = os.environ.get("CC", "cc")


def cli(*arguments):
    return subprocess.run([sys.executable, "-m", "circuit2vult.owned_jack", *map(str, arguments)],
                          cwd=ROOT, capture_output=True, timeout=10)


@unittest.skipUnless(shutil.which(CC), "requires a C99 compiler")
class OwnedJackC99Tests(unittest.TestCase):
    def test_compiled_numeric_probe_matches_json_ngspice_and_reset(self):
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            source, binary = root / "probe.c", root / "probe"
            declaration = json.loads(FIXTURE.read_bytes())
            edges = [event["time_s"] for event in declaration["events"]]
            declaration["times_s"] = sorted(declaration["times_s"] + edges)
            declared = root / "declaration.json"
            declared.write_text(json.dumps(declaration))
            generated = cli(declared, "--c99-rate", RATE)
            self.assertEqual(generated.returncode, 0, generated.stderr)
            source.write_bytes(generated.stdout)
            subprocess.run([CC, "-std=c99", "-pedantic", "-Wall", "-Wextra", "-Werror",
                            "-O2", str(source), "-o", str(binary)], check=True, timeout=15)
            once = subprocess.check_output([binary], timeout=5)
            self.assertEqual(subprocess.check_output([binary, "--repeat"], timeout=5), once * 2)
            output = np.loadtxt(io.BytesIO(once), delimiter=",")
            reference = json.loads(cli(declared).stdout)["samples"]
            expected = [[r["time_s"], int(r["declared_state"] == "inserted"), r["tip_v"],
                         r["common_v"], r["contact_current_a"]] for r in reference]
            np.testing.assert_allclose(output, expected, atol=1e-12, rtol=0)
            # Check the right-continuous declared state at the exact grid edges.
            edge_rows = output[np.isin(output[:, 0], edges)]
            np.testing.assert_array_equal(edge_rows[:, 1], (1, 0))
            np.testing.assert_allclose(edge_rows[:, 2], (1e-7, 0.990099), atol=5e-9, rtol=0)
            # Simulator steps can bracket an edge; compare SPICE away from exact edges.
            sampled = output[~np.isin(output[:, 0], edges)]
            direct = trace()
            for out_col, spice_col in ((2, 3), (3, 2)):
                np.testing.assert_allclose(sampled[:, out_col],
                                           np.interp(sampled[:, 0], direct[:, 0], direct[:, spice_col]),
                                           atol=1e-4, rtol=0)

    def test_off_grid_and_out_of_range_are_refused_without_source(self):
        for rate, reason in ((48000, b"fixed sample grid"), (500001, b"must be an integer")):
            generated = cli(FIXTURE, "--c99-rate", rate)
            self.assertNotEqual(generated.returncode, 0)
            self.assertEqual(generated.stdout, b"")
            self.assertIn(reason, generated.stderr)
