import gzip
import json
from pathlib import Path
from unittest import TestCase
ROOT=Path(__file__).resolve().parents[1]


class AudioutNominalRateTests(TestCase):
    def test_actual_reference_frozen_rate_map_is_not_host(self):
        r=json.loads(gzip.decompress((ROOT/"database/source-revision-audits/len-audiout-nominal-rate-296.json.gz").read_bytes()))
        self.assertEqual(r["actual_terminal_AC_observations"],1280)
        for rate,count in zip(r["rates"],(816,944,1168,1232,1280)):
            a=[v for v in r["rows"] if v["rate"]==rate and v["active"]]
            i=[v for v in r["rows"] if v["rate"]==rate and not v["active"]]
            self.assertEqual((len(a),len(i)),(1280,1280))
            self.assertEqual(sum(v["pass"] for v in a),count)
            self.assertTrue(all(v["pass"] for v in i))
            self.assertTrue(all(v["mapped_hz"]<=40000 for v in a))
        self.assertFalse(r["real_resampling_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
