import json
from pathlib import Path
from unittest import TestCase
import numpy as np
from scripts.check_len_audiout_coherent_fit import candidates,reconstruct,FREQS,TRAIN,HOLDOUT
ROOT=Path(__file__).resolve().parents[1]


class AudioutCoherentFitTests(TestCase):
    def test_algebraic_terminal_reconstruction_uses_common_and_differential(self):
        d=np.array([1.+2j,-3.+4j]);c=np.array([.001+.002j,.003-.001j])
        v=reconstruct(d,c)
        np.testing.assert_allclose(v[:,0]-v[:,1],d)
        np.testing.assert_allclose((v[:,0]+v[:,1])/2,c)
        self.assertEqual(len(candidates()),128)
        self.assertFalse(set(FREQS)&(set(TRAIN)|set(HOLDOUT)))

    def test_frozen_actual_holdout_all_ports(self):
        r=json.loads((ROOT/"database/source-revision-audits/len-audiout-coherent-fit-289.json").read_text())
        self.assertEqual((r["basis_cases"],r["actual_terminal_AC_observations"]),(32,1536))
        self.assertEqual(len(r["rows"]),3072)
        self.assertEqual(sum(v["active"] for v in r["rows"]),1536)
        for v in r["rows"]:
            self.assertTrue(v["independent_terminals"]["pass"])
            self.assertTrue(v["coherent_diff_common"]["pass"])
        self.assertFalse(r["refit"])
        self.assertFalse(r["whole_circuit_DSP_qualified"])
