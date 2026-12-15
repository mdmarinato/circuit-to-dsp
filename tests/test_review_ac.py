"""Reviewed AC conversion and independent failure controls."""

from copy import deepcopy
from ctypes.util import find_library
from pathlib import Path
from unittest import TestCase, skipUnless
from unittest.mock import patch
import math
import shutil

import numpy as np

from scripts.review_ac import ac_template, passive_network, solve, validate
from scripts.review_dc import reconstruct

ROOT = Path(__file__).resolve().parents[1]


def series():
    report = dict(
        sha256="fixture",
        page=1,
        possible_gaps=[],
        components=[],
        wires=[{"net": n} for n in ("drive", "mid", "probe", "common")],
    )
    for index, (kind, a, b) in enumerate(
        (
            ("source candidate", "common", "drive"),
            ("resistor", "drive", "mid"),
            ("inductor", "mid", "probe"),
            ("capacitor", "probe", "common"),
        ),
        1,
    ):
        report["components"].append(dict(index=index, kind=kind, pins=[{"net": a}, {"net": b}]))
    review = ac_template(report)
    review.update(ground="common", output="probe", phase_deg=0, frequency_hz=1000, confirmed=True)
    review["parts"]["1"].update(first="drive", name="V1", value=10)
    review["parts"]["2"].update(name="R1", value=100)
    review["parts"]["3"].update(name="L1", reactance_ohm=50)
    review["parts"]["4"].update(name="C1", reactance_ohm=-40)
    return report, review


class ReviewedACTests(TestCase):
    def test_anchor_hints_do_not_choose_between_multiple_outputs(self):
        from circuit2dsp.inspection_wires import ac_anchor_hints

        report, _ = series()
        source = report["components"][0]
        source["polarity_hint"] = {"mark": "positive", "first": "drive"}
        self.assertIsNone(ac_anchor_hints(report))
        report["ports"] = [{"label": "OUT", "net": "probe"}]
        hints = ac_anchor_hints(report)
        self.assertEqual(hints, {"input": "drive", "ground": "common", "output": "probe"})
        review = ac_template({**report, "ac_anchor_hints": hints})
        self.assertEqual(review["ac_anchor_hints"], hints)
        self.assertFalse(review["confirmed"])
        self.assertIsNone(review["output"])
        self.assertIsNone(review["ground"])
        self.assertIsNone(review["parts"]["1"]["first"])
        for label, net in [("OUT", "mid"), ("IN", "common"), ("GND", "drive"), ("ground symbol", None)]:
            with self.subTest(label=label):
                controls = report["ports"] + [{"label": label, "net": net}]
                self.assertIsNone(ac_anchor_hints({**report, "ports": controls}))
        self.assertIsNone(ac_anchor_hints({**report, "possible_gaps": [{}]}))
        source["polarity_hint"]["mark"] = "arrow tail"
        self.assertIsNone(ac_anchor_hints(report))

    def test_series_impedance(self):
        report, q = series()
        parts, _, _ = passive_network(report, q)
        self.assertAlmostEqual(solve(parts, 1000), -40j / (100 + 10j))
        for key, value in [("3", 50 / (2000 * math.pi)), ("4", 1 / (40 * 2000 * math.pi))]:
            del q["parts"][key]["reactance_ohm"]
            q["parts"][key]["value"] = value
        for expected, actual in zip(parts, passive_network(report, q)[0], strict=True):
            self.assertEqual(expected[:3], actual[:3])
            self.assertTrue(math.isclose(expected[3], actual[3], rel_tol=1e-14))
        with self.assertRaises(ValueError):
            reconstruct(report, q)

    def test_incomplete_or_ambiguous_review(self):
        report, q = series()
        for key, v in (
            ("confirmed", False),
            ("confirmed", 1),
            ("frequency_hz", None),
            ("phase_deg", float("inf")),
            ("ground", "probe"),
            ("output", "drive"),
            ("output", "common"),
            ("sha256", "different"),
        ):
            with self.subTest(field=key), self.assertRaises(ValueError):
                passive_network(report, {**q, key: v})
        for change in (
            dict(reactance_ohm=0),
            dict(reactance_ohm=40),
            dict(value=1e-6),
            dict(pins=[]),
            dict(name="L2"),
        ):
            bad = deepcopy(q)
            bad["parts"]["4"].update(change)
            with self.assertRaises(ValueError):
                passive_network(report, bad)
        report["possible_gaps"] = [{"point": [0, 1]}]
        with self.assertRaises(ValueError):
            passive_network(report, q)

    def test_wrong_internal_probe_also_blocks_generation(self):
        report, review = series()
        branches, _, _ = passive_network(report, review)
        measured = [[solve(branches, hz), 0j] for hz in (20, 100, 500, 1000, 5000, 10000, 20000)]
        with (
            patch("scripts.review_ac.ac_responses", return_value={"review": measured}),
            patch("scripts.review_ac.analyze_netlist") as compiler,
        ):
            with self.assertRaisesRegex(ValueError, "phasors disagree"):
                validate(report, review)
            compiler.assert_not_called()

    def test_invalid_reference_blocks_generation(self):
        with (
            patch("scripts.review_ac.ac_responses", return_value={"review": [0j] * 7}),
            patch("scripts.review_ac.analyze_netlist") as compiler,
        ):
            with self.assertRaisesRegex(ValueError, "phasors disagree"):
                validate(*series())
            compiler.assert_not_called()

    @skipUnless(
        find_library("ngspice")
        and shutil.which("node")
        and (ROOT / "node_modules/.bin/vultc").exists(),
        "Install ngspice and Vult",
    )
    def test_compiled_filter_and_mutation(self):
        evidence, source = validate(*series())
        self.assertIn("fun filter_sample", source)
        self.assertEqual(set(evidence["probes"]), {"probe", "mid"})
        self.assertEqual(evidence["probes"]["probe"]["volts"], evidence["output_volts"])
        mid = evidence["probes"]["mid"]
        self.assertEqual(len(mid["transfer"]), len(evidence["analog_hz"]))
        self.assertAlmostEqual(complex(*mid["volts"]), 100j / (100 + 10j), places=6)
        self.assertLess(evidence["max_vult_error"], 1e-6)
        self.assertAlmostEqual(complex(*evidence["output_volts"]), -400j / (100 + 10j), places=6)
        with patch("scripts.review_ac.impulse", return_value=(np.zeros(256), "bad")):
            with self.assertRaisesRegex(ValueError, "Compiled Vult"):
                validate(*series())
