"""Separate frozen inductive corpus and current-unit receipt controls."""

import json
import shutil
import unittest
from unittest.mock import patch

from scripts import check_mna_rlc_corpus as corpus


class PopulationTests(unittest.TestCase):
    def setUp(self):
        self.manifest=json.loads(corpus.MANIFEST.read_text())
        self.source=corpus.rc.MANIFEST.read_bytes()

    def test_frozen_population_and_separate_strata(self):
        cases=corpus.population(corpus.ROOT,self.manifest,self.source)
        self.assertEqual(len(cases),17)
        self.assertEqual({c["name"] for c,_ in cases if c["eligibility"]=="eligible"},
                         {"loaded_rl.cir","series_rlc.cir","series_rlc_band_pass.cir",
                          "series_rlc_high_pass.cir","parallel_resonator.cir"})

    def test_base_manifest_and_overlay_drift_block_before_run(self):
        with patch.object(corpus.audit,"run_rlc") as run:
            with self.assertRaisesRegex(ValueError,"manifest digest"):
                corpus.run(manifest=self.manifest,source_bytes=self.source+b"\n")
            self.manifest["cases"].pop()
            with self.assertRaisesRegex(ValueError,"membership"):
                corpus.run(manifest=self.manifest,source_bytes=self.source)
            run.assert_not_called()

    def test_current_probe_missing_or_wrong_unit_cannot_pass(self):
        cases=corpus.population(corpus.ROOT,self.manifest,self.source)
        lookup={c["sha256"]:c for c,_ in cases}
        first=next(c for c,_ in cases if c["eligibility"]=="eligible")
        for mode in ("missing","wrong_unit","reversed","blocked"):
            def mocked(data):
                c=lookup[corpus.sha256(data).hexdigest()]
                probes={}
                for p in c["probes"]:
                    key="peak_abs_error_a_per_v" if p.startswith("inductor:") else "peak_abs_error_v_per_v"
                    probes[p]={"passed":True,key:0.}
                    if p in c["branch_pins"]:
                        probes[p]["positive"],probes[p]["negative"]=c["branch_pins"][p]
                if c==first:
                    if mode=="blocked":
                        return {"status":"blocked"}
                    current=next(p for p in probes if p.startswith("inductor:"))
                    if mode=="missing":
                        del probes[current]
                    elif mode=="wrong_unit":
                        probes[current]["peak_abs_error_v_per_v"]=probes[current].pop("peak_abs_error_a_per_v")
                    else:
                        probes[current]["positive"],probes[current]["negative"]=probes[current]["negative"],probes[current]["positive"]
                return {"status":"passed","input_sha256":c["sha256"],
                        "probes":probes,"product":{"passed":True}}
            with self.subTest(mode=mode),patch.object(corpus.audit,"run_rlc",side_effect=mocked):
                result=corpus.run(manifest=self.manifest,source_bytes=self.source)
            self.assertEqual(result["status"],"incomplete")
            self.assertEqual(result["counts"]["passed"],4)
            self.assertEqual(result["counts"]["out_of_scope"],12)


@unittest.skipUnless((corpus.ROOT/"node_modules/.bin/vultc").is_file() and shutil.which("node"),
                     "Pinned Vult and Node required.")
class NumericCorpusTests(unittest.TestCase):
    def test_all_five_inductive_examples(self):
        result=corpus.run()
        self.assertEqual(result["status"],"passed")
        self.assertEqual(result["counts"],{"passed":5,"failed":0,"blocked":0,"out_of_scope":12})
        probes=[name for c in result["cases"] if c["status"]=="passed" for name in c["audit"]["probes"]]
        self.assertEqual(len(probes),18)
        self.assertEqual(sum(p.startswith("inductor:") for p in probes),5)
