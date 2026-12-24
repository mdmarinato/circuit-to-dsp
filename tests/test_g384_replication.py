"""Scope a gain-control replication separately from EDA and plugin qualification."""
import io
import json
from unittest import TestCase
from unittest.mock import patch

from scripts import check_g384_control, check_g384_replication


class G384ReplicationTest(TestCase):
    def report(self, auto_status="measured_signed_contrast", options=()):
        deltas = {"p000": .002, "p005": .59, "p011": .60}
        def observations(_root, spec):
            key = spec["config"]["permutation_id"]
            return {**spec, "long_minus_short_retained_fraction": deltas[key],
                    "status": "contrast_not_supported" if key == "p000" else auto_status}
        meta = {key: {"config": {"permutation_id": key}, "status": "metadata_verified"} for key in deltas}
        with (patch.object(check_g384_replication, "inputs", return_value=meta),
              patch.object(check_g384_replication, "evaluate", side_effect=observations) as evaluate,
              patch("sys.stdout", new_callable=io.StringIO) as stream):
            status = check_g384_replication.main([".", *options])
            return status, json.loads(stream.getvalue()), evaluate.call_count

    def test_fixed_result_is_observed_not_false_failure(self):
        status, report, count = self.report()
        self.assertEqual(status, 0)
        self.assertEqual(count, 3)
        self.assertEqual(report["revision"], check_g384_control.REVISION)
        self.assertEqual(report["runs"]["p000"]["status"], "observed_fixed_release_control")
        self.assertAlmostEqual(report["runs"]["p000"]["long_minus_short_retained_fraction"], .002)

    def test_auto_failure_is_not_overridden_and_metadata_does_not_read_cv(self):
        self.assertEqual(self.report("contrast_not_supported")[0], 1)
        status, report, count = self.report(options=("--metadata-only",))
        self.assertEqual(status, 0)
        self.assertEqual(count, 0)
        self.assertTrue(all(x["status"] == "metadata_verified" for x in report["runs"].values()))
