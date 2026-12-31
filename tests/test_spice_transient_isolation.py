"""Transient reference worker must not inherit earlier circuit options."""
import subprocess
import unittest
from unittest.mock import patch

import numpy as np

from scripts.spice_decks import diode_probes

BASE=".netlist\nR1 in out 1k\nC1 out 0 10n\n.end"
POISON=BASE.replace(".end",".options cshunt=1u\n.end")


class TransientIsolationTests(unittest.TestCase):
    def test_cshunt_does_not_poison_next_reactive_reference(self):
        stimulus=np.zeros(128);stimulus[16:64]=.125
        def measure(deck):
            return diode_probes(deck,stimulus,48000,("out",),sweep=False)[2]["out"]
        a,b,c=measure(BASE),measure(POISON),measure(BASE)
        self.assertGreater(np.max(abs(a-b)),.1)
        np.testing.assert_array_equal(a,c)

    def test_failed_worker_refuses(self):
        stimulus=np.zeros(16)
        with patch("scripts.spice_decks.subprocess.run",side_effect=subprocess.CalledProcessError(2,["worker"])):
            with self.assertRaisesRegex(ValueError,"Isolated ngspice"):
                diode_probes(BASE,stimulus,48000,("out",),sweep=False)
        for output in ('{}','{"dc_in":null,"dc_out":null,"audio":{"out":[0]}}'):
            with self.subTest(output=output),patch("scripts.spice_decks.subprocess.run",return_value=subprocess.CompletedProcess([],0,stdout=output)):
                with self.assertRaisesRegex(ValueError,"Incomplete isolated"):
                    diode_probes(BASE,stimulus,48000,("out",),sweep=False)
