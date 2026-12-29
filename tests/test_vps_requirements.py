"""Regression coverage for the preflight that must run before service changes."""

from importlib import metadata
import os
import shutil
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless

from scripts import check_vps_requirements as check


ROOT = Path(__file__).resolve().parents[1]


class VpsRequirementsTests(TestCase):
    def test_nested_pins_detect_missing_and_wrong_versions(self):
        files = {
            "requirements-review.txt": "# Review dependencies\n-r requirements.txt\nopencv-python-headless==5.1.0.95\n",
            "requirements.txt": "numpy==2.3.5\npdfplumber==0.11.9\ndefusedxml==0.7.1\n",
        }
        installed = {"numpy": "2.3.4", "pdfplumber": "0.11.9", "opencv-python-headless": "5.1.0.95"}

        def version(name):
            if name not in installed:
                raise metadata.PackageNotFoundError(name)
            return installed[name]

        pins = list(check.pinned_requirements(files.__getitem__))
        self.assertEqual(check.dependency_errors(pins, version), [
            "numpy: installed 2.3.4, required 2.3.5", "Missing defusedxml==0.7.1",
        ])
        installed.update(numpy="2.3.5", defusedxml="0.7.1")
        self.assertEqual(check.dependency_errors(pins, version), [])

    def test_unsupported_and_recursive_manifest_fail_closed(self):
        for line in ("numpy>=2", "-r ../requirements.txt", "-r requirements-review.txt", "-e ."):
            with self.subTest(line=line), self.assertRaises(ValueError):
                list(check.pinned_requirements(lambda _: line))

    @skipUnless(os.name == "posix" and shutil.which("bash") and shutil.which("flock"), "Linux Bash/flock required")
    def test_deploy_rejects_new_missing_pin_before_checkout_or_restart(self):
        # A real disposable Git checkout has an older active revision and a new
        # target requirement. Stub only the host-specific commands: no systemd,
        # network or physical VPS is touched.
        with TemporaryDirectory() as temp:
            root = Path(temp)
            repo = root / "checkout"
            repo.mkdir()
            def git(*args):
                return subprocess.check_output(["git", *args], cwd=repo, text=True).strip()
            git("init", "-q")
            git("config", "user.name", "Preflight test")
            git("config", "user.email", "preflight@example.invalid")
            (repo / ".gitignore").write_text(".venv/\nnode_modules/\n")
            (repo / "requirements-review.txt").write_text("-r requirements.txt\n")
            (repo / "requirements.txt").write_text("# older revision\n")
            git("add", ".")
            git("commit", "-qm", "Old")
            old = git("rev-parse", "HEAD")
            (repo / "scripts").mkdir()
            (repo / "scripts/check_vps_requirements.py").write_bytes((ROOT / "scripts/check_vps_requirements.py").read_bytes())
            (repo / "requirements.txt").write_text("circuit2dsp-vps-test-missing==1.0\n")
            (repo / "package-lock.json").write_text("{}\n")
            git("add", ".")
            git("commit", "-qm", "Target")
            target = git("rev-parse", "HEAD")
            git("branch", "target", target)
            git("switch", "-q", "--detach", old)
            git("remote", "add", "origin", str(repo))
            bin_dir = root / "bin"
            bin_dir.mkdir()
            log = root / "systemctl.log"
            host = {
                "systemctl": f'printf "%s\\n" "$*" >> "{log}"\nif [ "$1" = show ]; then printf "%s\\n" "{repo}"; else exit 99; fi',
                "node": "cat >/dev/null", "tesseract": "printf 'eng\\n'", "sudo": "exit 99",
            }
            for name, body in host.items():
                script = bin_dir / name
                script.write_text("#!/bin/sh\n" + body + "\n")
                script.chmod(0o755)
            (repo / ".venv/bin").mkdir(parents=True)
            (repo / ".venv/bin/python").symlink_to(sys.executable)
            (repo / "node_modules/.bin").mkdir(parents=True)
            vult = repo / "node_modules/.bin/vultc"
            vult.write_text("#!/bin/sh\nexit 0\n")
            vult.chmod(0o755)
            env = {**os.environ, "PATH": str(bin_dir) + os.pathsep + os.environ["PATH"]}
            for mode in ("--dry-run", "--public"):
                with self.subTest(mode=mode):
                    result = subprocess.run(["bash", str(ROOT / "scripts/deploy-vps.sh"), target, "refs/heads/target", mode],
                                            cwd=repo, env=env, capture_output=True, text=True)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn("Missing circuit2dsp-vps-test-missing==1.0", result.stderr)
                    self.assertIn("No checkout or restart was performed", result.stderr)
                    self.assertEqual(git("rev-parse", "HEAD"), old)
                    self.assertEqual(git("status", "--porcelain"), "")
            self.assertTrue(all(line.startswith("show ") for line in log.read_text().splitlines()))
