"""Visual component coverage is not native PCB membership."""
import copy
import json
from hashlib import sha256
from unittest import TestCase
from scripts.check_bmc041_visible_connectivity import ROOT,R,CAPS,POTS,TL074,TL072,HEADER,verify


class BMC041VisibleConnectivityTests(TestCase):
    def test_receipt(self):
        raw=(ROOT/"database/source-revision-audits/bmc041-visible-connectivity-791.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),"2df29baa18a9ed7d49adc39713799467ba447b0d2549d78f7ac059a4250be6d9")
        r=json.loads(raw)
        self.assertEqual(r["component_counts"],{"capacitors":8,"opamp_packages":3,"pots":2,"resistors":32})
        self.assertEqual(r["reviewed_terminal_incidences_with_Eurorack"],132)
        self.assertTrue(r["TL074_actual_package_membership_unknown"])
        self.assertTrue(r["actual_jack_and_MOTM_numbering_unknown"])
        self.assertFalse(r["native_PCB_continuity_qualified"])

    def test_endpoint_mutations(self):
        self.assertEqual(verify(R,CAPS,POTS,TL074,TL072,HEADER),132)
        with self.assertRaises(ValueError):verify(R[:-1],CAPS,POTS,TL074,TL072,HEADER)
        q=copy.deepcopy(TL074);q["plus2_sum"]["9"]="pneg1"
        with self.assertRaises(ValueError):verify(R,CAPS,POTS,q,TL072,HEADER)
        q=dict(TL072);q["6"],q["5"]=q["5"],q["6"]
        with self.assertRaises(ValueError):verify(R,CAPS,POTS,TL074,q,HEADER)
        q=list(CAPS);c=q[-1];q[-1]=(c[0],c[1],c[3],c[2],c[4])
        with self.assertRaises(ValueError):verify(R,tuple(q),POTS,TL074,TL072,HEADER)
