"""Frozen JSON declarations give inspection diagnostics, never a compiled model."""
from contextlib import redirect_stderr, redirect_stdout
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from circuit2vult.cmos_startup_inspect import inspect_startup_fixture, main

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures/cmos_startup/inspection_only.json"
RAW = FIXTURE.read_bytes()


def report(fixture):
    return inspect_startup_fixture(json.dumps(fixture).encode("ascii"))


def codes(result):
    return {d["code"] for d in result["diagnostics"]}


class CMOSStartupInspect(unittest.TestCase):
    def test_explicit_network_provenance_and_nonzero_parasitics(self):
        result = inspect_startup_fixture(RAW)
        self.assertEqual(result["status"], "inspection_only")
        self.assertFalse(result["export_ready"])
        self.assertTrue(result["topology_matches"])
        self.assertEqual(result["input_sha256"], sha256(RAW).hexdigest())
        self.assertEqual(result["network"]["passives"]["C1"]["pins"], ["OUT", "TIMING"])
        self.assertEqual(result["mos_evidence"]["P2"]["pins"],
                         {"d":"OUT", "g":"STAGE1", "s":"VDD", "b":"VDD"})
        self.assertEqual(codes(result),
                         {"unsupported_device_parasitics", "two_stage_startup_solver_not_qualified"})
        self.assertEqual(result["mos_evidence"]["N2"]["parameters_si"]["CBD"], 2e-10)
        self.assertFalse({"source", "netlist", "audio", "artifacts"} & result.keys())

    def test_geometry_model_missing_parameters_and_swapped_terminals(self):
        fixture = json.loads(RAW)
        m = fixture["mos"]
        m["P1"]["pins"]["d"], m["P1"]["pins"]["b"] = m["P1"]["pins"]["b"], m["P1"]["pins"]["d"]
        del m["N1"]["geometry_si"]["W"]
        del m["N2"]["parameters_si"]["CBD"]
        m["P2"]["level"] = 2
        result = report(fixture)
        self.assertFalse(result["topology_matches"])
        self.assertEqual(result["mos_evidence"], {})
        self.assertTrue({"unsupported_terminal_mapping", "unresolved_geometry",
                         "unresolved_parameters", "unsupported_mos_model"}.issubset(codes(result)))
        missing = next(r for r in result["diagnostics"] if r["code"] == "unresolved_parameters")
        self.assertEqual(missing["missing"], ["CBD"])

    def test_loaded_output_wrong_cap_and_distinct_startup(self):
        fixture = json.loads(RAW)
        fixture["startup"]["mode"] = "seeded_periodic"
        result = report(fixture)
        self.assertTrue(result["topology_matches"])
        self.assertIsNone(result["startup"])
        self.assertIn("unsupported_initial_state", codes(result))
        fixture["startup"]["mode"] = "operating_point"
        self.assertEqual(report(fixture)["startup"]["mode"], "operating_point")
        fixture["passives"]["C1"]["pins"] = ["OUT", "0"]
        fixture["output"]["external_load"] = "unknown"
        result = report(fixture)
        self.assertFalse(result["topology_matches"])
        self.assertTrue({"unsupported_passive_mapping", "unsupported_output"}.issubset(codes(result)))

    def test_never_accepts_plain_spice_ambiguous_json_or_overflow(self):
        invalid = (b"Ordinary external SPICE\nM1 d g s b FOO\n.end\n",
                   RAW.replace(b'"supply_v": 4.5', b'"supply_v": 4.5, "supply_v": 5'),
                   RAW.replace(b'"supply_v": 4.5', b'"supply_v": NaN'),
                   b"["*2000+b"]"*2000,
                   b" "*12300+RAW)
        for raw in invalid:
            with self.subTest(size=len(raw)), self.assertRaises(ValueError):
                inspect_startup_fixture(raw)
        bad = inspect_startup_fixture(RAW.replace(b'"supply_v": 4.5', b'"supply_v": 1e99'))
        self.assertIn("unsupported_supply", codes(bad))
        self.assertIsNone(bad["network"])

    def test_cli_visible_report_never_writes_a_bundle(self):
        with TemporaryDirectory() as temp:
            path = Path(temp) / "model.json"
            path.write_bytes(RAW)
            out = StringIO()
            with redirect_stdout(out):
                self.assertEqual(main([str(path)]), 0)
            self.assertFalse(json.loads(out.getvalue())["export_ready"])
            self.assertEqual(list(Path(temp).iterdir()), [path])
            path.write_bytes(b"* untrusted SPICE")
            with redirect_stderr(StringIO()) as err:
                self.assertEqual(main([str(path)]), 2)
            self.assertIn("refused", err.getvalue())
