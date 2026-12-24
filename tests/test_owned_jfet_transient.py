"""Independently qualify only the declared authored capacitive transient."""
import unittest

from scripts.check_owned_jfet_transient import check


class OwnedJFETTransientTests(unittest.TestCase):
    def test_native_level_one_jfet_and_load_cap(self):
        receipt = check()
        self.assertEqual(receipt["probes"], 14)
        self.assertEqual(receipt["hardware"], "not_run")
        self.assertEqual(receipt["scope"], "authored_jfet_external_cap_transient_only")
