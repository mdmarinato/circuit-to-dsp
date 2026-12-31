"""Exercise the default CLI from input bytes to measured export files."""

import json
import os
import stat
import subprocess
import sys
import unittest
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from circuit2dsp.converter import ROOT, analyze_netlist
from circuit2vult.automatic import compare_graphs, convert, read_components, read_graph
from scripts.review_raster_rc import review_image

CLI = ROOT / "circuit2vult/circuit2vult.py"
EXAMPLES = ROOT / "examples"
KICAD = ROOT / "fixtures/kicad"


class AutomaticConversionTests(unittest.TestCase):
    def setUp(self):
        work = TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.work = Path(work.name)
        self.out = self.work / "measured filter"

    def invoke(self, path, *args, code=0):
        process = subprocess.run(
            [sys.executable, CLI, path, "--out", self.out, *args],
            cwd=self.work, text=True, capture_output=True, timeout=60,
        )
        self.assertEqual(process.returncode, code, process.stderr + process.stdout)
        return json.loads(process.stdout)

    def test_vector_to_measured_export_preserves_values_pins_and_exact_bytes(self):
        path = EXAMPLES / "vector_rc.pdf"
        self.assertEqual(self.invoke(path)["status"], "passed")
        report = json.loads((self.out / "report.json").read_text())
        self.assertEqual(report["input_sha256"], sha256(path.read_bytes()).hexdigest())
        self.assertEqual(report["hardware"], "not_run")
        self.assertEqual(len(report["measurement"]["points"]), 64)
        for name, key in (("circuit.cir", "netlist_sha256"), ("Circuit.vult", "source_sha256")):
            content = (self.out / name).read_bytes()
            self.assertEqual(sha256(content).hexdigest(), report["measurement"][key])
        parts = report["graph"]["components"]
        self.assertEqual([(p["id"], p["literal"], [pin["node"] for pin in p["pins"]]) for p in parts],
                         [("r1", "10k", ["in", "out"]), ("c1", "100n", ["out", "0"])])
        self.assertTrue(all("point" in pin for p in parts for pin in p["pins"]))
        self.assertIn("empty", self.invoke(path, code=1)["reason"])
        self.assertEqual(json.loads((self.out / "report.json").read_text()), report)

    def test_bundled_pdfs_match_their_netlists_in_the_cli(self):
        for name, netlist in (("vector_rc.pdf", "rc_low_pass.cir"),
                              ("loaded_rc_multipage.pdf", "loaded_rc.cir")):
            with self.subTest(name=name):
                self.out = self.work / name
                reference = EXAMPLES / netlist
                self.invoke(EXAMPLES / name, "--reference", reference)
                report = json.loads((self.out / "report.json").read_text())
                self.assertEqual(report["reference"]["status"], "matched")
                self.assertEqual(report["reference"]["sha256"], sha256(reference.read_bytes()).hexdigest())
                self.assertEqual(report["status"], "passed")

    def test_batch_rejects_pdf_when_its_reference_changes(self):
        from scripts.report_netlists import measure

        pdf = self.work / "vector_rc.pdf"
        pdf.write_bytes((EXAMPLES / pdf.name).read_bytes())
        (self.work / "rc_low_pass.cir").write_text("R1 in out 20k\nC1 out 0 100n")
        report = measure(self.work)
        self.assertFalse(report["passed"])
        case = report["cases"][pdf.name]
        self.assertEqual(case["reference_file"], "rc_low_pass.cir")
        self.assertIn("reference", case["reason"])
        self.assertEqual(case["status"], "unverified")

    def test_library_cases_are_distinct_from_reviewed_models(self):
        from scripts import report_netlists as batch

        # Cover the inventory without re-running the full numerical suite in make verify.
        with (
            patch.object(batch, "automatic_case", side_effect=lambda *_: {"status": "passed"}),
            patch.object(batch, "bundle", return_value=batch.OUTPUT.read_text()),
            patch.object(batch, "check_reviewed", return_value={"status": "failed"}),
        ):
            report = batch.bundled_report()
        self.assertFalse(report["passed"])
        files = {path.name for path in EXAMPLES.glob("*.cir")}
        variants = {
            "studio/bmc037-follower.cir",
            "studio/bmc067-inverter.cir",
            "studio/bmc068-negative.cir",
            "studio/bmc068-positive.cir",
            "studio/bmc074-negative.cir",
            "studio/bmc074-positive.cir",
            "studio/monotron-delay.cir",
            "studio/len-popp-attenuator.cir",
            "studio/rc-low-pass.cir",
            "studio/rc-high-pass.cir",
            "studio/rlc-low-pass.cir",
            "studio/sallen-key.cir",
            "studio/diode-clipper.cir",
            "studio/rc-ladder-c2-disconnected.cir",
            "studio/rc-ladder-c3-disconnected.cir",
            "studio/rc-ladder-c3-connected.cir",
            "studio/variable-rc-c2-connected.cir",
            "studio/variable-rc-c3-disconnected.cir",
            "studio/variable-rc-c3-connected.cir",
        }
        expected = files | {"vector_rc.pdf", "loaded_rc_multipage.pdf"} | variants
        self.assertEqual(set(report["cases"]), expected)
        self.assertEqual(report["counts"], {"passed": len(expected)})
        self.assertEqual(report["compiled_bundle"]["status"], "matched")
        self.assertEqual(report["cases"]["studio/monotron-delay.cir"]["scope"], "isolated branch")
        self.assertEqual(set(report["reviewed_models"]), set(batch.REVIEWED))
        self.assertEqual(len(report["studio"]), 22)
        for key in ("variable-rc", "rc-ladder"):
            self.assertEqual(len(report["studio"][key]["automatic_cases"]), 4)
        self.assertNotIn("automatic_cases", report["studio"]["differential-drive"])
        self.assertEqual(report["studio"]["monotron-delay"]["automatic_cases"], ["studio/monotron-delay.cir"])
        self.assertEqual(report["studio"]["monotron-delay"]["reviewed_model"], "monotron-delay")

    def test_batch_requires_a_check_for_every_studio_entry(self):
        from scripts.report_netlists import measure

        item = {"id": "new-model", "source_asset": "examples/model.sp", "mode": "drive"}
        with self.assertRaisesRegex(ValueError, "No verification path for new-model"):
            measure(self.work, [item])
        (self.work / "unknown.pdf").write_bytes((EXAMPLES / "vector_rc.pdf").read_bytes())
        (self.work / "model.sp").write_text("R1 in out 10k")
        report = measure(self.work)
        self.assertFalse(report["passed"])
        self.assertEqual(report["counts"], {"unverified": 2})

    def test_batch_blocks_stale_kernels_and_missing_reviewed_models(self):
        from scripts import report_netlists as batch

        records = batch.studio_records()
        with (
            patch.object(batch, "automatic_case", side_effect=lambda *_: {"status": "passed"}),
            patch.object(batch, "check_reviewed", return_value={"status": "passed"}),
            patch.object(batch, "bundle", return_value="stale") as bundle,
            patch.object(batch, "studio_records", return_value=records),
        ):
            report = batch.bundled_report()
            self.assertFalse(report["passed"])
            self.assertEqual(report["compiled_bundle"]["status"], "unverified")
            bundle.return_value = batch.OUTPUT.read_text()
            self.assertTrue(batch.bundled_report()["passed"])
            records.remove(next(item for item in records if item["id"] == "cgs26"))
            report = batch.bundled_report()
            self.assertFalse(report["passed"])
            self.assertIn("coverage", report["reason"])
            self.assertEqual(report["compiled_bundle"]["status"], "matched")

    def test_multi_page_and_nonlinear_exports(self):
        for name, analysis in (("loaded_rc_multipage.pdf", "ac"), ("diode_clipper.cir", "dc_tran")):
            with self.subTest(name=name):
                report = convert(EXAMPLES / name, self.work / name)
                self.assertEqual(report["status"], "passed")
                self.assertEqual(report["analysis"], analysis)
                if analysis == "ac":
                    self.assertEqual({p["origin"]["page"] for p in report["graph"]["components"]}, {1, 2})

    def test_reactive_diode_export_requires_both_transient_checks(self):
        fast = self.work / "fast.cir"
        fast.write_text("R1 in out 1k\nC1 out 0 10n\nD1 out 0 DGE")
        failed = self.invoke(fast, code=1)
        self.assertEqual(failed["status"], "failed")
        self.assertFalse(failed["measurement"]["runs"]["sine_burst"]["passed"])
        self.assertFalse(self.out.exists())

        self.assertEqual(self.invoke(EXAMPLES / "diode_ac_coupled.cir")["analysis"], "tran")
        report = json.loads((self.out / "report.json").read_text())
        self.assertEqual(report["hardware"], "not_run")
        self.assertEqual(report["reference"]["status"], "not_run")
        self.assertTrue(all(r["passed"] for r in report["measurement"]["runs"].values()))
        self.assertEqual(report["measurement"]["source_sha256"],
                         sha256((self.out / "Circuit.vult").read_bytes()).hexdigest())

    def test_batch_report_keeps_failures_and_missing_evidence(self):
        from scripts.report_netlists import measure

        self.assertFalse(measure(self.work)["passed"])
        (self.work / "fast.cir").write_text("R1 in out 1k\nC1 out 0 10n\nD1 out 0 DGE")
        (self.work / "unknown.cir").write_text("R1 in out 1k\nD1 out 0 mystery")
        (self.work / "valid.cir").write_bytes((EXAMPLES / "rc_low_pass.cir").read_bytes())
        report = measure(self.work)
        self.assertFalse(report["passed"])
        self.assertEqual(report["counts"], {"passed": 1, "failed": 1, "unverified": 1})
        self.assertIn("reason", report["cases"]["unknown.cir"])
        self.assertIn("runs", report["cases"]["fast.cir"]["measurement"])

    def test_batch_rejects_distinct_files_with_exact_and_lowercase_names(self):
        self.invoke(EXAMPLES / "rc_low_pass.cir")
        manifest = self.work / "blocks.json"
        manifest.write_text(json.dumps({"blocos": [{"nome": "Voice", "tipo": "FILTRO"}]}))
        vult, spice = self.work / "vult", self.work / "spice"
        vult.mkdir()
        spice.mkdir()
        lower_vult = vult / "voice.vult"
        lower_spice = spice / "voice.cir"
        exact_vult = vult / "Voice.vult"
        exact_spice = spice / "Voice.cir"
        lower_vult.write_bytes((self.out / "Circuit.vult").read_bytes())
        lower_spice.write_bytes((self.out / "circuit.cir").read_bytes())
        if exact_vult.exists():
            self.skipTest("requires a case-sensitive filesystem for distinct filenames")

        def batch(code, status):
            result = subprocess.run(
                [sys.executable, ROOT / "circuit2vult/validate.py", manifest, vult, "--spice-dir", spice],
                cwd=self.work, capture_output=True, text=True, timeout=60,
            )
            self.assertEqual(result.returncode, code, result.stderr + result.stdout)
            report = json.loads((vult / "validation_report.json").read_text())
            self.assertEqual(report["status"], status)
            return report

        self.assertEqual(batch(0, "passed")["resumo"]["passaram"], 1)
        for path in (exact_vult, exact_spice):
            with self.subTest(path=path):
                path.write_text("invalid; must not be silently ignored")
                report = batch(1, "unverified")
                self.assertEqual(report["resultados"], [])
                self.assertEqual(report["unverified"][0]["block"], "Voice")
                self.assertIn(f"{path.name} and {path.name.lower()}", report["unverified"][0]["reason"])
                path.unlink()
        lower_vult.rename(exact_vult)
        lower_spice.rename(exact_spice)
        self.assertEqual(batch(0, "passed")["resumo"]["passaram"], 1)

    @unittest.skipUnless(os.name == "posix", "requires POSIX directory permissions")
    def test_cli_preserves_empty_output_permissions_on_failure_success_and_retry(self):
        source = EXAMPLES / "rc_low_pass.cir"
        self.out.mkdir()
        self.out.chmod(0o750)
        original = self.out.stat()
        malformed = self.work / "invalid.cir"
        malformed.write_text("invalid netlist")
        self.assertEqual(self.invoke(malformed, code=1)["status"], "unverified")
        self.assertEqual(list(self.out.iterdir()), [])
        self.assertEqual(self.out.stat().st_ino, original.st_ino)
        self.assertEqual(stat.S_IMODE(self.out.stat().st_mode), 0o750)
        self.assertEqual(self.invoke(source)["status"], "passed")
        exported = {path.name: path.read_bytes() for path in self.out.iterdir()}
        self.assertEqual(set(exported), {"Circuit.vult", "circuit.cir", "report.json"})
        self.assertEqual(stat.S_IMODE(self.out.stat().st_mode), 0o750)
        self.assertEqual((self.out.stat().st_uid, self.out.stat().st_gid), (original.st_uid, original.st_gid))
        self.assertEqual(self.invoke(source, code=1)["status"], "unverified")
        self.assertEqual({path.name: path.read_bytes() for path in self.out.iterdir()}, exported)
        self.assertEqual(stat.S_IMODE(self.out.stat().st_mode), 0o750)

    @unittest.skipUnless(os.name == "posix", "requires symbolic link creation")
    def test_cli_rejects_output_symlinks_without_writing_the_target(self):
        target = self.work / "elsewhere"
        self.out.symlink_to(target, target_is_directory=True)
        for exists in (False, True):
            with self.subTest(exists=exists):
                if exists:
                    target.mkdir()
                result = self.invoke(EXAMPLES / "rc_low_pass.cir", code=1)
                self.assertIn("not a symbolic link", result["reason"])
                self.assertEqual(self.out.readlink(), target)
                if exists:
                    self.assertEqual(list(target.iterdir()), [])
                else:
                    self.assertFalse(target.exists())

    def test_export_refuses_destination_created_during_measurement(self):
        from circuit2vult.automatic import compare_filter

        def compare_then_reserve(*args, **kwargs):
            self.out.mkdir()
            return compare_filter(*args, **kwargs)

        with patch("circuit2vult.automatic.compare_filter", side_effect=compare_then_reserve):
            with self.assertRaisesRegex(ValueError, "output directory changed"):
                convert(EXAMPLES / "rc_low_pass.cir", self.out)
        self.assertEqual(list(self.out.iterdir()), [])

    def test_ambiguous_inputs_and_controls_do_not_export(self):
        path = self.work / "directive.cir"
        path.write_text("R1 in out 10k\nC1 out 0 100n\n.tran 1u 10m\n")
        for source in (path, KICAD / "series_rlc_joined.pdf", KICAD / "sallen_key_swapped.pdf",
                       KICAD / "high_pass_open.pdf"):
            with self.subTest(source=source):
                self.assertEqual(self.invoke(source, code=1)["status"], "unverified")
                self.assertFalse(self.out.exists())

    def test_measured_mismatch_does_not_publish(self):
        wrong = analyze_netlist((EXAMPLES / "rc_high_pass.cir").read_bytes())
        with patch("circuit2vult.automatic.analyze_graph", return_value=wrong):
            report = convert(EXAMPLES / "vector_rc.pdf", self.out)
        self.assertEqual(report["status"], "failed")
        self.assertFalse(self.out.exists())

    def test_scan_recognizes_the_exact_file_bytes_measured_by_hash(self):
        image=self.work/"selected.JPG"
        payload=b"original selected bytes"
        image.write_bytes(payload)
        allocated=[]
        def recognize(source, evidence):
            allocated.append(source)
            image.write_bytes(b"concurrent adjustment")
            self.assertEqual(source.suffix,".JPG")
            self.assertEqual(sha256(source.read_bytes()).hexdigest(),evidence["pdf_sha256"])
            self.assertEqual(source.read_bytes(),payload)
            return {"draft_review":{"components":[
                {"id":"R1","value":"10k","pins":[{"net":"IN"},{"net":"OUT"}]},
                {"id":"C1","value":"100n","pins":[{"net":"OUT"},{"net":"GND"}]},
            ]}}
        with patch("circuit2vult.automatic.propose_scan",side_effect=recognize):
            graph,kind=read_graph(image,payload,sha256(payload).hexdigest())
        self.assertEqual(kind,"scan")
        self.assertEqual(len(graph["components"]),2)
        self.assertEqual(len(allocated),1)
        self.assertNotEqual(image,allocated[0])
        self.assertFalse(allocated[0].exists())

    def test_missing_opencv_explains_how_to_enable_scan_recognition(self):
        source = ROOT / "fixtures/raster/high_pass_scan.pdf"
        name = "circuit2vult.automatic.propose_scan"
        with patch(name, side_effect=ModuleNotFoundError(name="cv2")):
            with self.assertRaisesRegex(ValueError, "requirements-review.txt"):
                convert(source, self.out, EXAMPLES / "rc_high_pass.cir")
        with patch(name, side_effect=ModuleNotFoundError(name="unrelated")):
            with self.assertRaises(ModuleNotFoundError):
                convert(source, self.out, EXAMPLES / "rc_high_pass.cir")
        self.assertFalse(self.out.exists())

    def test_scan_requires_complete_independent_pin_and_value_match(self):
        scans = ROOT / "fixtures/raster"
        path = scans / "high_pass_scan.pdf"
        reference = EXAMPLES / "rc_high_pass.cir"
        self.assertIn("--reference", self.invoke(path, code=1)["reason"])
        self.invoke(scans / "high_pass_open_scan.pdf", "--reference", reference, code=1)
        self.assertFalse(self.out.exists())
        self.invoke(path, "--reference", reference)
        report = json.loads((self.out / "report.json").read_text())
        self.assertEqual(report["reference"]["status"], "matched")
        self.assertEqual(report["reference"]["sha256"], sha256(reference.read_bytes()).hexdigest())
        self.assertEqual(report["graph"]["components"][0]["origin"]["kind"], "scan")

    def test_reference_rejects_different_values_and_pin_roles(self):
        reference = self.work / "reference.cir"
        source = KICAD / "sallen_key.pdf"
        deck = (EXAMPLES / "sallen_key.cir").read_text()
        for changed in (deck.replace("10k", "11k"), deck.replace("out out b", "out b out"),
                        deck.replace("in a", "in b"), deck.replace("R2", "R3")):
            reference.write_text(changed)
            with self.assertRaisesRegex(ValueError, "reference"):
                convert(source, self.out, reference)
            self.assertFalse(self.out.exists())
        reference.write_text(deck.replace("10k", "10000").replace(" a ", " mid "))
        result = convert(source, self.out, reference)
        self.assertEqual(result["reference"]["nodes"]["a"], "mid")

    def test_image_suffixes_use_the_scan_reader(self):
        path = ROOT / "fixtures/raster/high_pass_scan.pdf"
        image = review_image(path, {"pdf_sha256": sha256(path.read_bytes()).hexdigest()})
        for suffix in (".PNG", ".jpeg", ".JPEG"):
            with self.subTest(suffix=suffix):
                scan = self.work / ("input" + suffix)
                image.save(scan)
                packet = {"pdf_sha256": sha256(scan.read_bytes()).hexdigest()}
                self.assertEqual(review_image(scan, packet).size, image.size)
        self.invoke(self.work / "input.PNG", "--reference", EXAMPLES / "rc_high_pass.cir")
        report = json.loads((self.out / "report.json").read_text())
        self.assertEqual(report["input_kind"], "scan")
        self.assertEqual(report["reference"]["status"], "matched")

    def test_reference_values_do_not_round_to_a_false_match(self):
        graph = read_components(b"R1 in out 1k\nC1 out 0 100n")
        reference = read_components(b"R1 in out 1.0000000000000000000000000000001k\nC1 out 0 100n")
        with self.assertRaisesRegex(ValueError, "R1 value"):
            compare_graphs(graph, reference)
