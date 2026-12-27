"""Offline CLI, fail-closed topology, and independent ngspice timing checks."""

from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from circuit2dsp.spice_runtime import load_spice
from circuit2vult.ideal_self_sensing_sw import solve

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures/ideal-self-sensing-sw/startup.txt"
SOURCE = FIXTURE.read_bytes()

# Separately written native SPICE circuit; no profile translation or solver
# coefficients are used as simulator inputs.
ORACLE = """An independent one-node switch oscillator transient
Vsrc rail 0 8.2
Rsource rail ramp 15k
Cstore ramp 0 82n IC=0.6
Sshunt ramp 0 ramp 0 latching OFF
.model latching SW(RON=220 ROFF=5Meg VT=3.9 VH=1.3)
.tran 50n 8m 0 50n UIC
.end
"""


class SelfSensingTest(unittest.TestCase):
    def test_offline_entry_point_emits_only_receipt_or_fails_without_stdout(self):
        cmd = [sys.executable, "-m", "circuit2vult.ideal_self_sensing_sw"]
        response = json.loads(subprocess.check_output(cmd + [str(FIXTURE)], timeout=5))
        self.assertEqual(response["source_sha256"], sha256(SOURCE).hexdigest())
        self.assertGreater(response["first_close_s"], response["charge_s"])
        self.assertGreater(response["first_reopen_s"], response["first_close_s"])
        with TemporaryDirectory() as directory:
            ref = Path(directory) / "loaded.txt"
            ref.write_bytes(SOURCE + b"load OUT 0 100000\n")
            refused = subprocess.run(cmd + [str(ref)], capture_output=True, timeout=5)
            self.assertEqual(refused.returncode, 2)
            self.assertEqual(refused.stdout, b"")

    def test_rejects_pins_load_foreign_models_and_illegal_initial_state(self):
        for malformed in (
            SOURCE.replace(b"output OUT 0 unloaded", b"output VDD 0 unloaded"),
            SOURCE.replace(b"0 unloaded", b"0 loaded"),
            SOURCE + b"load OUT 0 100000\n",
            SOURCE.replace(b"OUT 0 OUT 0 off", b"0 OUT OUT 0 off"),
            SOURCE.replace(b"OUT 0 OUT 0 off", b"OUT 0 0 OUT off"),
            SOURCE.replace(b"OUT 0 OUT 0 off", b"OUT 0 VDD 0 off"),
            SOURCE.replace(b"OUT 0 OUT 0 off", b"OUT 0 OUT 0 on"),
            SOURCE.replace(b"15000", b"NaN"),
            SOURCE.replace(b"0.6", b"6"),
            SOURCE.replace(b"1.3", b"3.9"),
            SOURCE.replace(b"1.3", b"0"),
            SOURCE.replace(b"1.3", b"99"),
            SOURCE.replace(b"0.6", b"0.6\x0b"),
            ORACLE.encode(),
        ):
            with self.subTest(source=malformed), self.assertRaises(ValueError):
                solve(malformed)

    def test_rejects_either_nonoscillating_equilibrium(self):
        for malformed in (SOURCE.replace(b"5000000", b"12000"),
                          SOURCE.replace(b"off 220", b"off 12000")):
            with self.subTest(source=malformed), self.assertRaisesRegex(ValueError, "equilibria"):
                solve(malformed)

    def test_independent_ngspice_startup_peaks_and_steady_period(self):
        spice = load_spice()
        spice.ngSpice_Init(*([None] * 7))

        def cmd(text):
            self.assertEqual(spice.ngSpice_Command(text.encode()), 0, text)

        with TemporaryDirectory() as directory:
            src = Path(directory) / "oracle.cir"
            table = Path(directory) / "transient.dat"
            cases = (
                (SOURCE, ORACLE),
                (SOURCE.replace(b"82e-9", b"120e-9"), ORACLE.replace("82n", "120n")),
            )
            for profile, deck in cases:
                with self.subTest(deck=deck):
                    model = solve(profile)
                    src.write_text(deck)
                    table.unlink(missing_ok=True)
                    try:
                        cmd(f"source {src}")
                        cmd("run")
                        cmd("set wr_singlescale")
                        cmd(f"wrdata {table} v(ramp)")
                        t, voltage = np.loadtxt(table).T
                        slope = np.diff(voltage)
                        peaks = np.flatnonzero((slope[:-1] > 0) & (slope[1:] < 0)) + 1
                        troughs = np.flatnonzero((slope[:-1] < 0) & (slope[1:] > 0)) + 1
                        self.assertGreaterEqual(len(peaks), 5)
                        self.assertGreaterEqual(len(troughs), 5)
                        self.assertAlmostEqual(float(voltage[0]), model.initial_v, delta=1e-5)
                        self.assertLess(abs(t[peaks[0]] - model.first_close_s), 2e-7)
                        self.assertLess(abs(t[troughs[0]] - model.first_reopen_s), 2e-7)
                        self.assertLess(np.max(np.abs(voltage[peaks] - model.upper_v)), .01)
                        self.assertLess(np.max(np.abs(voltage[troughs] - model.lower_v)), .01)
                        self.assertLess(np.max(np.abs(np.diff(t[peaks]) - model.period_s)), 3e-7)
                        self.assertLess(np.max(np.abs(t[troughs[:len(peaks) - 1]] - t[peaks[:-1]]
                                                      - model.discharge_s)), 2e-7)
                        self.assertLess(np.max(np.abs(t[peaks[1:]] - t[troughs[:len(peaks) - 1]]
                                                      - model.charge_s)), 2e-7)
                    finally:
                        cmd("unset wr_singlescale")
                        cmd("destroy all")
                        cmd("remcirc")
