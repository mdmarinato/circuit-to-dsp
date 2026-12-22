"""Exercise the optional local Circuit2WDF path and its export gate."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless
from unittest.mock import patch

import numpy as np

from circuit2dsp.converter import ROOT, analyze_netlist
from circuit2dsp.wdf import LATENCY, OVERSAMPLE, Unsupported, lowpass, reduce_graph, studio_wdf, wdf_namespace, wdf_source
from circuit2vult.automatic import convert, read_components
from circuit2vult.wdf import compare, render
from scripts.compare_wdf import measure, write_view
from scripts.report_rc_fidelity import digest, impulse

EXAMPLES = ROOT / "examples"
HEADER = os.getenv("CHOWDSP_WDF_HEADER")


class WdfTests(TestCase):
    def test_offline_view_escapes_filenames_and_keeps_existing_files(self):
        with TemporaryDirectory() as temp:
            view = Path(temp) / "out.html"
            cases = {"</script>.cir": {"status": "passed", "sweep": {}},
                     "unverified.cir": {"status": "failed"}}
            write_view(view, cases)
            text = view.read_text()
            self.assertIn(r"\u003c/script>.cir", text)
            self.assertNotIn("</script>.cir", text)
            self.assertNotIn("unverified.cir", text)
            with self.assertRaises(FileExistsError):
                write_view(view, cases)

    def test_series_parallel_reduction(self):
        graph = read_components((EXAMPLES / "loaded_rc.cir").read_bytes())
        tree = reduce_graph(graph)
        self.assertEqual(len(tree.ports), 5)
        self.assertEqual(sorted(kind for kind, *_ in tree.joins),
                         ["parallel", "parallel", "series", "series"])
        code = wdf_source(tree, wdf_namespace(graph))
        self.assertNotIn("stage", code)
        self.assertNotIn("#include", code)

    def test_studio_wave_source(self):
        for name in ("rc_low_pass", "rc_high_pass", "loaded_rc", "series_rlc"):
            data = (EXAMPLES / f"{name}.cir").read_bytes()
            graph = read_components(data)
            sources = studio_wdf(graph)
            self.assertEqual(sources["cpp"], wdf_source(reduce_graph(graph), wdf_namespace(graph)))
            reference, _ = impulse(analyze_netlist(data)["source"])
            compiled, _ = impulse(sources["vult"])
            np.testing.assert_allclose(compiled, reference, atol=1e-9, rtol=0)

    def test_studio_rejects_active_and_non_tree_graphs(self):
        from circuit2dsp.circuit_graph import parse_netlist
        for data in ("R1 in out 10k\nD1 out 0 DSI", "VR1 in out 10k\nC1 out 0 100n",
                     "R1 in out 1k\nR2 out a 1k\nR3 a 0 1k"):
            with self.assertRaises(Unsupported):
                studio_wdf(parse_netlist(data))

    def test_interpolation_band_edges(self):
        taps = lowpass()
        np.testing.assert_array_equal(taps, taps[::-1])
        self.assertAlmostEqual(taps.sum(), 1)
        hz = np.fft.rfftfreq(65536, 1 / (48000 * OVERSAMPLE))
        response = abs(np.fft.rfft(taps, 65536))
        self.assertLess(np.max(abs(response[hz <= 20000] ** 2 - 1)), 1e-5)
        self.assertLess(np.max(response[hz >= 28000]), 1e-5)

    @skipUnless(shutil.which("c++"), "requires a C++17 compiler")
    def test_host_processor_matches_direct_convolution_and_detects_wrong_phase(self):
        data = (EXAMPLES / "series_rlc.cir").read_bytes()
        graph = read_components(data)
        namespace = wdf_namespace(graph)
        with TemporaryDirectory() as tmp:
            source = wdf_source(reduce_graph(graph), namespace)
            *traces, host = render(Path(tmp), source, namespace, host=True)
        # Independent, non-streaming interpolation and decimation of the impulse.
        taps = lowpass()
        reference = np.convolve(np.convolve(traces[-1], taps * OVERSAMPLE), taps)[::OVERSAMPLE]
        np.testing.assert_allclose(host, reference[:len(host)], rtol=0, atol=1e-12)
        self.assertEqual(len(host), len(traces[0]) + LATENCY)
        baseline, _ = impulse(analyze_netlist(data)["source"])
        result = compare(traces, baseline, data.decode(), host)
        self.assertEqual(result["status"], "passed")
        self.assertLess(result["oversampled_48k"]["vs_nominal_spice"]["max_gain_db"], 0.17)
        self.assertGreater(result["wdf_by_rate_hz"][48000]["vs_nominal_spice"]["max_gain_db"], 18)
        sweep = result["sweep"]
        self.assertEqual(len(sweep["hz"]), 64)
        for key, metrics in (("native", result["wdf_by_rate_hz"][48000]),
                             ("oversampled", result["oversampled_48k"])):
            error = np.subtract(sweep[key + "_db"], sweep["ngspice_db"])
            self.assertAlmostEqual(max(abs(error)), metrics["vs_nominal_spice"]["max_gain_db"])
            self.assertAlmostEqual(max(np.abs(sweep[key + "_phase_error"])),
                                   metrics["vs_nominal_spice"]["max_phase_deg"])
        shifted = compare(traces, baseline, data.decode(), np.roll(host, 1))
        self.assertEqual(shifted["status"], "failed")

    def test_no_implicit_replacement(self):
        for name in ("bridge_rc", "variable_rc", "sallen_key", "diode_clipper"):
            with self.subTest(name=name), self.assertRaises(Unsupported):
                reduce_graph(read_components((EXAMPLES / f"{name}.cir").read_bytes()))
        with self.assertRaisesRegex(Unsupported, "OUT"):
            reduce_graph(read_components(b"R1 in out 1k\nR2 out a 2k\nC1 a 0 47n"))

    def test_unpinned_header_blocked_before_build(self):
        with self.assertRaisesRegex(ValueError, "pinned"):
            measure(EXAMPLES / "loaded_rc.cir", b"")

    def test_no_partial_output_for_unsupported_or_failed_comparisons(self):
        with TemporaryDirectory() as temp:
            out = Path(temp) / "bundle"
            unsupported = convert(EXAMPLES / "sallen_key.cir", out, wdf=True)
            self.assertEqual(unsupported["status"], "unsupported")
            self.assertFalse(out.exists())
            with patch("circuit2vult.wdf.verify_wdf", return_value=("bad", {"status": "failed"})):
                failed = convert(EXAMPLES / "loaded_rl.cir", out, wdf=True)
            self.assertEqual(failed["status"], "failed")
            self.assertFalse(out.exists())

    @skipUnless(shutil.which("node"), "requires Node.js")
    def test_cli_explains_missing_tools_and_can_retry_without_wdf(self):
        with TemporaryDirectory() as temp:
            folder = Path(temp)
            out = folder / "bundle"
            tool_path = folder / "bin"
            tool_path.mkdir()
            command = [sys.executable, ROOT / "circuit2vult/circuit2vult.py",
                       EXAMPLES / "rc_low_pass.cir", "--out", out]
            env = {**os.environ, "PATH": str(tool_path)}

            def invoke(*flags):
                result = subprocess.run([*command, *flags], cwd=folder, env=env, capture_output=True, text=True)
                return result.returncode, json.loads(result.stdout)

            code, result = invoke()
            self.assertEqual((code, result["status"]), (1, "unverified"))
            self.assertIn("Install it and put node on PATH", result["reason"])
            self.assertFalse(out.exists())

            (tool_path / "node").symlink_to(shutil.which("node"))
            code, result = invoke("--wdf")
            self.assertEqual((code, result["status"]), (1, "unverified"))
            self.assertIn("C++17 compiler named c++ on PATH", result["reason"])
            self.assertIn("rerun without WDF", result["reason"])
            self.assertFalse(out.exists())

            code, result = invoke()
            self.assertEqual((code, result["status"]), (0, "passed"))
            self.assertTrue((out / "Circuit.vult").is_file())
            self.assertFalse((out / "CircuitWdf.h").exists())

    @skipUnless(shutil.which("c++"), "requires a C++17 compiler")
    def test_cli_emits_the_measured_header_from_a_pdf(self):
        with TemporaryDirectory() as temp:
            out = Path(temp) / "bundle"
            result = subprocess.check_output([
                sys.executable, ROOT / "circuit2vult/circuit2vult.py", EXAMPLES / "vector_rc.pdf",
                "--reference", EXAMPLES / "rc_low_pass.cir", "--wdf", "--out", out], cwd=temp)
            report = json.loads((out / "report.json").read_text())
            self.assertEqual(report["reference"]["status"], "matched")
            self.assertTrue((out / "Circuit.vult").is_file())
            wdf = report["wdf"]
            self.assertEqual(wdf["status"], "passed")
            self.assertEqual(wdf["processor"], json.loads(result)["wdf"])
            self.assertEqual(set(wdf["wdf_by_rate_hz"]), {"48000", "96000", "192000", "384000"})
            self.assertEqual(wdf["source_sha256"], digest((out / "CircuitWdf.h").read_bytes()))

    @skipUnless(shutil.which("c++"), "requires a C++17 compiler")
    def test_reversed_pins_and_wrong_resistance(self):
        data = (EXAMPLES / "loaded_rc.cir").read_bytes()
        with TemporaryDirectory() as temp:
            folder = Path(temp)
            deck = folder / "reversed.cir"
            deck.write_bytes(data.replace(b"out 0", b"0 out").replace(b"in stage", b"stage in"))
            self.assertEqual(measure(deck, None)["status"], "passed")
            mutated = read_components(data.replace(b"10k", b"11k"))
            namespace = wdf_namespace(mutated)
            traces = render(folder, wdf_source(reduce_graph(mutated), namespace), namespace)
            baseline, _ = impulse(analyze_netlist(data)["source"])
            result = compare(traces, baseline, data.decode())
            self.assertEqual(result["status"], "failed")
            self.assertGreater(result["peak_vs_vult_48k"], 1e-6)

    @skipUnless(shutil.which("c++"), "requires a C++17 compiler")
    def test_multiport_preserves_bridge_polarity_and_floating_probe(self):
        bridge = (EXAMPLES / "bridge_rc.cir").read_bytes()
        for data in (bridge, bridge.replace(b"a out", b"out a"),
                     b"R1 in out 1k\nR2 out a 2k\nC1 a 0 47n"):
            with self.subTest(data=data), TemporaryDirectory() as temp:
                path = Path(temp) / "input.cir"
                path.write_bytes(data)
                result = measure(path, None)
                self.assertEqual(result["topology"], "linear_multiport")
                self.assertEqual(result["status"], "passed", result)

    @skipUnless(HEADER, "set CHOWDSP_WDF_HEADER to the pinned single header")
    def test_optional_library_cross_check(self):
        result = measure(EXAMPLES / "parallel_resonator.cir", Path(HEADER).read_bytes())
        self.assertEqual(result["status"], "passed")
        self.assertLess(result["chowdsp_wdf"]["peak_difference"], result["peak_limit"])
