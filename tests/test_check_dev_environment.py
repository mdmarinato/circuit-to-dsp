from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import unittest
from unittest.mock import patch

from scripts import check_dev_environment as env


class DevEnvironmentTest(unittest.TestCase):
    def test_unavailable_browser_and_loopback_are_environment_only(self):
        with patch.object(env.shutil, "which", return_value=None), \
             patch.object(env, "find_spec", return_value=None), \
             patch.object(env, "load_spice", side_effect=OSError("no library")), \
             patch.object(env, "loopback", side_effect=PermissionError("local socket denied")), \
             TemporaryDirectory() as tmp:
            result = env.inventory(Path(tmp))
        self.assertEqual(result["scope"], "environment_only")
        self.assertEqual(result["product_tests"], "not_run")
        self.assertEqual(result["chromium"]["status"], "blocked")
        self.assertIn("ipv4_loopback", result["chromium"]["missing_prerequisites"])
        self.assertFalse(any(result["focused_prerequisites_observed"].values()))

    def test_executable_and_socket_do_not_certify_browser_launch(self):
        with patch.object(env.shutil, "which", return_value="/example"), \
             patch.object(env, "find_spec", return_value=True), \
             patch.object(env, "load_spice", return_value=True), \
             patch.object(env, "loopback", return_value=None), \
             patch.object(env, "unix_stream", return_value=None), \
             patch.object(env.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, "ok\n")):
            result = env.inventory(Path("/example"))
        self.assertEqual(result["chromium"]["status"], "launch_not_tested")
        self.assertEqual(result["product_tests"], "not_run")
        self.assertTrue(all(result["focused_prerequisites_observed"].values()))

    def test_linux_unix_only_denial_blocks_chromium_not_focused_software(self):
        with patch.object(env.sys, "platform", "linux"), \
             patch.object(env.shutil, "which", return_value="/example"), \
             patch.object(env, "find_spec", return_value=True), \
             patch.object(env, "load_spice", return_value=True), \
             patch.object(env, "loopback", return_value=None), \
             patch.object(env, "unix_stream", side_effect=PermissionError("AF_UNIX denied")), \
             patch.object(env.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, "ok\n")):
            result = env.inventory(Path("/example"))
        self.assertEqual(result["chromium"]["status"], "blocked")
        self.assertEqual(result["chromium"]["missing_prerequisites"], ["unix_stream"])
        self.assertTrue(all(result["focused_prerequisites_observed"].values()))

    def test_version_probe_timeout_reports_unavailable(self):
        with patch.object(env.subprocess, "run", side_effect=subprocess.TimeoutExpired("vultc", 5)):
            response = env.probe(lambda: env.vult_version(Path("/example")))
        self.assertFalse(response["available"])
