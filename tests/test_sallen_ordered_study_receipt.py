"""Research receipt binds exact ordered forms and original refusal identities."""
from copy import deepcopy
import json
from pathlib import Path
import shutil
import unittest

from scripts import check_sallen_two_word as frozen
from scripts import check_sallen_ordered_holdout as prospective
from scripts.verify_sallen_ordered_study import verify,verify_row,verify_controls

ROOT=Path(__file__).resolve().parents[1]


class ResearchScopeTests(unittest.TestCase):
    def test_missing_population_and_wrong_profile_refuse(self):
        for profile in ("frozen","prospective","unknown"):
            with self.assertRaises(ValueError):
                verify({"cases":[]},profile=profile)

    def test_controls_cannot_be_promoted(self):
        controls=[{"name":"wrong_feedback","status":"guarded","destination_exists":False,"reason":"unity-gain follower"},
                  {"name":"near_static","status":"guarded","destination_exists":False,"reason":"measurable tail"},
                  {"name":"rounding_boundary","status":"guarded","destination_exists":False,"reason":"float32 coefficient rounding"}]
        verify_controls(controls)
        controls[0]["destination_exists"]=True
        with self.assertRaises(ValueError):
            verify_controls(controls)


@unittest.skipUnless((ROOT/"node_modules/.bin/vultc").is_file() and shutil.which("node") and shutil.which("c++"),
                     "Pinned Vult, Node and C++ required")
class RealResearchReceiptTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case,cls.reverse=frozen.POPULATION[0]
        cls.row=json.loads(json.dumps(frozen.evaluate(cls.case,reverse=cls.reverse,form="direct",ordered=True),allow_nan=False))

    def test_source_metric_and_ac_mutations(self):
        self.assertTrue(verify_row(self.case,self.reverse,"direct",self.row,"frozen",set()))
        for mutate in (
            lambda r:r.update(candidate_source_sha256="0"*64),
            lambda r:r.update(form="signed"),
            lambda r:r["metrics"].update(candidate_native_vs_js_v=1.),
            lambda r:r["metrics"].update(candidate_native_vs_proxy_v_per_v=1.),
            lambda r:r["candidate_measurement"]["points"][0].update(gain_error_db=10.),
            lambda r:r["candidate_wrapper"].update(filter_context_bytes=1),
        ):
            row=deepcopy(self.row);mutate(row)
            with self.assertRaises(ValueError):
                verify_row(self.case,self.reverse,"direct",row,"frozen",set())

    def test_real_guard_and_fabricated_guard(self):
        case,reverse=prospective.POPULATION[-1]
        row=frozen.evaluate(case,reverse=reverse,form="direct",ordered=True)
        row["partition"]="prospective_ordered"
        self.assertFalse(verify_row(case,reverse,"direct",row,"prospective",set()))
        self.assertEqual(row["status"],"original_guarded")
        fake={k:self.row[k] for k in ("name","form","partition","input_sha256","values")}
        fake.update(baseline={"status":"guarded","reason":"measurable tail"},status="original_guarded",candidate_passed=False)
        with self.assertRaisesRegex(ValueError,"did not reproduce"):
            verify_row(self.case,self.reverse,"direct",fake,"frozen",set())
