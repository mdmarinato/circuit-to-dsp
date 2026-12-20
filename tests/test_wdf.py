"""The optional WDF study must never broaden automatic export eligibility."""

import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless

from circuit2dsp.converter import ROOT, analyze_netlist
from circuit2dsp.wdf import Unsupported, wdf_namespace, wdf_source
from circuit2vult.automatic import convert, read_components
from circuit2vult.wdf import compare, render
from scripts.compare_wdf import measure
from scripts.report_rc_fidelity import impulse

EXAMPLES = ROOT / "examples"
HEADER = os.getenv("CHOWDSP_WDF_HEADER")


class WdfTests(TestCase):
    def test_series_parallel_reduction(self):
        graph = read_components((EXAMPLES / "loaded_rc.cir").read_bytes())
        code = wdf_source(graph)
        self.assertEqual(code.count("WDFParallelT"), 2)
        self.assertEqual(code.count("WDFSeriesT"), 2)
        self.assertEqual(code.count("PolarityInverterT"), 2)
        self.assertNotIn("stage", code)

    def test_no_implicit_replacement(self):
        for name in ("bridge_rc", "variable_rc", "sallen_key", "diode_clipper"):
            with self.subTest(name=name), self.assertRaises(Unsupported):
                wdf_source(read_components((EXAMPLES / f"{name}.cir").read_bytes()))
        with self.assertRaisesRegex(Unsupported, "OUT"):
            wdf_source(read_components(b"R1 in out 1k\nR2 out a 2k\nC1 a 0 47n"))

    def test_unpinned_header_blocked_before_build(self):
        with self.assertRaisesRegex(ValueError, "pinned"):
            measure(EXAMPLES / "loaded_rc.cir", b"")

    @skipUnless(HEADER, "set CHOWDSP_WDF_HEADER to the pinned single header")
    def test_reversed_pins_and_wrong_resistance(self):
        data = (EXAMPLES / "loaded_rc.cir").read_bytes()
        with TemporaryDirectory() as temp:
            folder = Path(temp)
            deck = folder / "reversed.cir"
            deck.write_bytes(data.replace(b"out 0", b"0 out").replace(b"in stage", b"stage in"))
            header = Path(HEADER).read_bytes()
            self.assertEqual(measure(deck, header)["status"], "passed")
            (folder / "chowdsp_wdf.h").write_bytes(header)
            mutated = read_components(data.replace(b"10k", b"11k"))
            traces = render(folder, wdf_source(mutated), wdf_namespace(mutated))
            baseline, _ = impulse(analyze_netlist(data)["source"])
            result = compare(traces, baseline, data.decode())
            self.assertEqual(result["status"], "failed")
            self.assertGreater(result["peak_vs_vult_48k"], 1e-6)
