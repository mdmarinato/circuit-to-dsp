"""Preserve every translated candidate observation including refused frequency points."""
import gzip,json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc041_candidate_ac import ROOT,candidate,LOAD_CASES,compare

class BMC041CandidateACTests(TestCase):
    def test_receipt(self):
        p=ROOT/"database/source-revision-audits/bmc041-candidate-ac-797.json"
        d=json.loads(p.read_bytes());packed=(ROOT/d["full_receipt_path"]).read_bytes()
        self.assertEqual(sha256(packed).hexdigest(),d["full_receipt_gzip_sha256"])
        raw=gzip.decompress(packed)
        self.assertEqual(sha256(raw).hexdigest(),"c650e891cca4c4cee43e7ff89a2e1913de710f93329d487554fa0aee0761e505")
        self.assertEqual(sha256(raw).hexdigest(),d["full_receipt_uncompressed_sha256"])
        r=json.loads(raw)
        self.assertEqual((len(r["rows"]),r["passes"],r["observation_passes"],r["null_passes"],r["null_observations"]),(252,152,1616,616,616))
        for row in r["rows"]:
            checks=[compare(complex(*a),complex(*b))for a,b in zip(row["actual"],row["ideal"])]
            self.assertEqual(row["pass"],all(c["pass"]for c in checks))
        self.assertFalse(r["native_POLY_engine_qualified"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
    def test_group_mapping(self):
        d=candidate(15.,(.25,.25),LOAD_CASES[1],(1.,-1.),{"TL074":"* mock74","TL072":"* mock72"})
        self.assertEqual(sum(x.startswith("X")and x.endswith("TL074")for x in d.splitlines()),8)
        self.assertEqual(sum(x.startswith("X")and x.endswith("TL072")for x in d.splitlines()),2)
        self.assertIn("Xminusout2 mpos2 mneg2 rail vn minus2 TL072",d)
        self.assertIn("Vcv cv 0 DC 0 AC 1.0 180",d)
