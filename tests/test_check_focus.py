from io import StringIO
import unittest

from scripts.check_focus import run_units


class CheckFocusTest(unittest.TestCase):
    def invoke(self, method):
        class Probe(unittest.TestCase):
            test_probe = method

        class Loader(unittest.TestLoader):
            def loadTestsFromName(self, name):
                return self.loadTestsFromTestCase(Probe)

        return run_units(("probe",), loader=Loader(), runner=unittest.TextTestRunner(stream=StringIO()))

    def test_success(self):
        self.assertEqual(self.invoke(lambda _: None)["status"], "passed")

    def test_skip_expected_failure_and_failure_do_not_pass(self):
        def fail(self):
            self.fail("negative control")

        def skip(self):
            self.skipTest("missing dependency")

        for method in (fail, skip, unittest.expectedFailure(lambda probe: fail(probe))):
            with self.subTest(method=method):
                self.assertEqual(self.invoke(method)["status"], "failed")

    def test_unknown_and_empty_fail_before_execution(self):
        with self.assertRaisesRegex(ValueError, "Could not select"):
            run_units(("not_an_actual_fixture",))
        with self.assertRaisesRegex(ValueError, "No focused tests"):
            run_units(())
