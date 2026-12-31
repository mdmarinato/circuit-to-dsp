"""Original ambiguous references remain distinct; guide evidence not source repair."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_digilfo_board_partition import ROOT,compare

class LenDigiLFOBoardPartitionTest(TestCase):
    def test_exact_receipt(self):
        raw=(ROOT/"database/source-revision-audits/len-digilfo-board-partition-566.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"753930ec61eb6e6a3aba385c402f5493927de60137f0749ce78f61789e15334c")
        r=json.loads(raw);c=r["unmodified_common_comparison"]
        self.assertEqual((c["common_contacts"],c["source_common_groups"],c["board_common_groups"]),(222,84,84))
        self.assertEqual((len(c["missing_contacts"]),len(c["extra_contacts"])),(10,10))
        self.assertTrue(c["bijective_common_partition"])
        self.assertEqual(r["unique_candidate_partition_match"],{"C?@610DAFA9":"C7","C?@610DB012":"C8","J?@610DB006":"J1"})
        a,b=r["value_compatible_candidate_permutations"]
        self.assertTrue(a["partition_comparison"]["bijective_common_partition"])
        self.assertEqual(a["partition_comparison"]["common_contacts"],232)
        self.assertFalse(b["partition_comparison"]["bijective_common_partition"])
        self.assertTrue(r["candidate_map_not_applied_to_source"]);self.assertFalse(r["unannotated_source_renumbered"])
        self.assertFalse(r["actual_MCS_assembly_verified"])
    def test_partition_split_detected(self):
        s={("A","1"):0,("B","1"):0,("A","2"):1,("B","2"):1}
        b={("A","1"):1,("B","1"):1,("A","2"):2,("B","2"):2}
        self.assertTrue(compare(s,b)["bijective_common_partition"])
        b["B","1"]=2
        self.assertFalse(compare(s,b)["bijective_common_partition"])
