"""Ordered pair candidate is explicit; previous CLI source identities stay fixed."""
from hashlib import sha256
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import unittest

from circuit2dsp.kicad_spice import read_uploaded_netlist
from circuit2dsp.sallen_precision import experimental_two_word_sallen_source
from scripts import check_sallen_two_word as audit
from scripts.check_mna_sallen_key import STRATA,deck

ROOT=Path(__file__).resolve().parents[1]


class OrderedSallenScopeTests(unittest.TestCase):
    def test_previous_sources_unchanged_and_ordered_explicit(self):
        low=next(c for c,r in audit.POPULATION if c.name=="low_corner" and not r)
        graph=read_uploaded_netlist(deck(low))
        hashes={"direct":"34c853fadba31d29d4f67018a4fab941449a457fe7085b61eacbf455701ed5a6",
                "signed":"064777117422cf4d0ffbd8a58db92f13758223fb43ae56e5d0eba086824be559"}
        for form in ("direct","signed"):
            source=experimental_two_word_sallen_source(graph,form=form)
            ordered=experimental_two_word_sallen_source(graph,form=form,ordered=True)
            self.assertEqual(sha256(source.encode()).hexdigest(),hashes[form])
            self.assertEqual(source,experimental_two_word_sallen_source(graph,form=form,ordered=False))
            self.assertNotEqual(source,ordered)
            self.assertIn("ordered",ordered.splitlines()[0])
            self.assertIn("p0_e0",ordered)
            self.assertNotIn("p0_e0",source)

    def test_scope_and_denominator_retained(self):
        self.assertEqual(len(audit.POPULATION)*2,28)
        for form in ("direct","signed"):
            with self.assertRaises(ValueError):
                experimental_two_word_sallen_source(read_uploaded_netlist(deck(STRATA[-1])),form=form,ordered=True)
            with self.assertRaises(ValueError):
                experimental_two_word_sallen_source(read_uploaded_netlist(deck(STRATA[0],broken=True)),form=form,ordered=True)


@unittest.skipUnless((ROOT/"node_modules/.bin/vultc").is_file() and shutil.which("node") and shutil.which("c++"),
                     "Pinned Vult, Node and C++ required")
class OrderedSallenNativeTests(unittest.TestCase):
    def test_generated_cpp_retains_pair_boundaries(self):
        low=next(c for c,r in audit.POPULATION if c.name=="low_corner" and not r)
        graph=read_uploaded_netlist(deck(low))
        source=experimental_two_word_sallen_source(graph,form="direct",ordered=True)
        with TemporaryDirectory() as tmp:
            folder=Path(tmp)
            (folder/"Circuit.vult").write_text(source)
            subprocess.run([str(ROOT/"node_modules/.bin/vultc"),"-samplerate","48000","-ccode","-o","circuit","Circuit.vult"],
                           cwd=folder,check=True,timeout=30,capture_output=True)
            cpp=(folder/"circuit.cpp").read_text()
        self.assertIn("p0_e0 = (p0_ph + (- p0_prod));",cpp)
        self.assertIn("p0_e1 = (p0_e0 + p0_pl);",cpp)
        self.assertIn("p0_e = (p0_ae + p0_be);",cpp)

    def test_low_corner_both_forms_recover_without_gate_change(self):
        low=next(c for c,r in audit.POPULATION if c.name=="low_corner" and not r)
        for form in ("direct","signed"):
            with self.subTest(form=form):
                row=audit.evaluate(low,form=form,ordered=True)
                self.assertTrue(row["candidate_passed"],row.get("status"))
                self.assertLessEqual(row["metrics"]["candidate_native_vs_js_v"],1e-7)
                self.assertLessEqual(row["metrics"]["candidate_js_vs_reference_v"],1e-10)
                self.assertTrue(row["candidate_wrapper"]["wrapper_passed"])
                self.assertEqual(row["candidate_context_bytes"],24)
