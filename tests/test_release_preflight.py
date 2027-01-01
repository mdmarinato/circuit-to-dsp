"""Exercise read-only release identity and the publisher's no-mutation branches."""

from copy import deepcopy
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import MagicMock, Mock, patch
from urllib.error import HTTPError

from scripts.check_release_preflight import github_reader, local_digests, preflight

TAG = "v0.10.0-rc.3"
COMMIT = "6a" * 20
REPO = "mdmarinato/circuit-to-dsp"
ROOT = Path(__file__).resolve().parents[1]


class ReleasePreflightTests(unittest.TestCase):
    def setUp(self):
        work = TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.directory = Path(work.name)
        for name in ("circuit2dsp-0.10.0-rc.3.zip", "circuit2dsp-0.10.0-rc.3.tar.gz",
                     "poc-00.html", "SHA256SUMS.txt"):
            (self.directory / name).write_text(name)
        self.existing = {"tag_name": TAG, "draft": False, "prerelease": True, "assets": [
            {"name": name, "state": "uploaded", "digest": digest, "size": size}
            for name, (digest, size) in local_digests(TAG, self.directory).items()
        ]}

    def check(self, metadata, source=COMMIT):
        reader = Mock(side_effect=[{"sha": source}, metadata])
        result = preflight(REPO, TAG, COMMIT, self.directory, reader)
        self.assertEqual(reader.call_args_list[0].args[0],
                         f"repos/{REPO}/commits/tags%2F{TAG}?per_page=1")
        self.assertEqual(reader.call_args_list[1].kwargs, {"allow_missing": True})
        return result

    def test_exact_match_skips_and_only_absence_allows_create(self):
        self.assertEqual(self.check(self.existing), "identical")
        self.assertEqual(self.check(None), "absent")

    def test_wrong_tag_commit_blocks_before_asset_lookup(self):
        with self.assertRaisesRegex(ValueError, "exact source"):
            self.check(None, source="ab" * 20)

    def test_wrong_release_flags_are_refused(self):
        for change in ({"draft": True}, {"prerelease": False}, {"tag_name": "v0.9.1"}):
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "publication status"):
                self.check(self.existing | change)

    def test_wrong_digests_missing_assets_sizes_and_names_are_refused(self):
        changes = [
            lambda a: a[0].update(digest="sha256:" + "0" * 64),
            lambda a: a[0].update(size=0),
            lambda a: a[0].update(state="new"),
            lambda a: a[0].update(name=a[1]["name"]),
            lambda a: a.pop(),
            lambda a: a.append(a[0]),
        ]
        for change in changes:
            invalid = deepcopy(self.existing)
            change(invalid["assets"])
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "asset"):
                self.check(invalid)

    def test_package_extras_and_symlinks_are_refused(self):
        extra = self.directory / "extra.zip"
        extra.write_text("extra")
        with self.assertRaisesRegex(ValueError, "exactly the four"):
            self.check(None)
        extra.unlink()
        poc = self.directory / "poc-00.html"
        poc.unlink()
        poc.symlink_to(self.directory / "SHA256SUMS.txt")
        with self.assertRaisesRegex(ValueError, "ordinary local"):
            self.check(None)

    def test_large_merge_uses_first_file_page_and_retains_metadata_limit(self):
        opener = MagicMock()
        with patch("scripts.check_release_preflight.build_opener", return_value=opener):
            read = github_reader("")
        page = opener.open.return_value.__enter__.return_value
        large = b"x" * 1_048_577

        def response(limit):
            url = opener.open.call_args.args[0].full_url
            if url.endswith(f"/commits/tags%2F{TAG}?per_page=1"):
                return json.dumps({"sha": COMMIT, "files": [{"patch": "first"}]}).encode()
            if url.endswith(f"/releases/tags/{TAG}"):
                return json.dumps(self.existing).encode()
            return large[:limit]

        page.read.side_effect = response
        self.assertEqual(preflight(REPO, TAG, COMMIT, self.directory, read), "identical")
        with self.assertRaisesRegex(ValueError, "metadata exceeded"):
            read("oversized")

    def test_only_404_on_release_lookup_counts_as_absence(self):
        opener = Mock()
        with patch("scripts.check_release_preflight.build_opener", return_value=opener):
            read = github_reader("")
            for status in (302, 401, 403, 429, 500):
                with self.subTest(status=status):
                    opener.open.side_effect = HTTPError("https://api.github.com/path", status, "test", {}, None)
                    with self.assertRaisesRegex(ValueError, f"HTTP {status}"):
                        read("path", allow_missing=True)
            opener.open.side_effect = HTTPError("https://api.github.com/path", 404, "test", {}, None)
            self.assertIsNone(read("path", allow_missing=True))
            opener.open.side_effect = HTTPError("https://api.github.com/path", 404, "test", {}, None)
            with self.assertRaisesRegex(ValueError, "HTTP 404"):
                read("path")


class ReleaseRetryTests(unittest.TestCase):
    def setUp(self):
        work = TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.git("init", "-q", "-b", "main")
        scripts = self.root / "scripts"
        scripts.mkdir()
        (scripts / "package_release.sh").write_text('git rev-parse HEAD > packaged\n')
        (self.root / "package.json").write_text(json.dumps({"version": TAG[1:]}))
        self.guard = scripts / "check_release_preflight.py"
        self.guard.write_text("original")
        self.git("add", ".")
        self.git("commit", "-qm", "release")
        self.revision = self.git("rev-parse", "HEAD")
        self.git("tag", TAG)
        self.guard.write_text("reviewed")
        self.git("commit", "-qam", "fix guard")
        self.tip = self.git("rev-parse", "HEAD")
        (self.root / "temp").mkdir()

    def git(self, *args):
        return subprocess.check_output(
            ["git", "-c", "user.name=Test", "-c", "user.email=test@example.org",
             "-c", "commit.gpgSign=false", "-c", "tag.gpgSign=false", *args],
            cwd=self.root, text=True,
        ).strip()

    def package(self, sha, ref="refs/heads/main", event="workflow_dispatch"):
        lines = (ROOT / ".github/workflows/release.yml").read_text().splitlines()
        start = lines.index("      - name: Package the tagged source and POC 00 reference")
        end = lines.index("      - name: Publish verified package")
        start = lines.index("        run: |", start, end)
        script = "\n".join(line[10:] for line in lines[start+1:end])
        env = {**os.environ, "GITHUB_EVENT_NAME": event, "GITHUB_REF": ref,
               "GITHUB_REF_NAME": ref.split("/")[-1], "RETRY_SHA": sha,
               "RUNNER_TEMP": str(self.root / "temp"), "GITHUB_ENV": str(self.root / "env")}
        return subprocess.run(["bash", "-e", "-o", "pipefail", "-c", script], cwd=self.root,
                              env=env, capture_output=True, text=True, timeout=10)

    def test_retry_packages_only_the_exact_tag_and_keeps_the_reviewed_guard(self):
        run = self.package(self.revision)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual((self.root / "packaged").read_text().strip(), self.revision)
        self.assertEqual(self.guard.read_text(), "original")
        self.assertEqual((self.root / "temp/check_release_preflight.py").read_text(), "reviewed")
        self.assertEqual((self.root / "env").read_text(), f"RELEASE_TAG={TAG}\n")

    def test_push_still_uses_the_tag_checkout(self):
        self.git("switch", "--detach", "-q", TAG)
        run = self.package("", "refs/tags/" + TAG, "push")
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual((self.root / "packaged").read_text().strip(), self.revision)
        self.assertEqual((self.root / "env").read_text(), f"RELEASE_TAG={TAG}\n")

    def test_retry_requires_main_full_sha_matching_tag_and_first_parent_history(self):
        for sha, ref in [(self.revision, "refs/heads/other"), (self.tip, "refs/heads/main"),
                         (self.revision[:12], "refs/heads/main"), ("HEAD", "refs/heads/main")]:
            self.assertNotEqual(self.package(sha, ref).returncode, 0)
        self.git("switch", "-q", "--orphan", "unrelated")
        (self.root / "scripts").mkdir()
        self.guard.write_text("reviewed")
        (self.root / "package.json").write_text(json.dumps({"version": TAG[1:]}))
        self.git("add", "scripts", "package.json")
        self.git("commit", "-qm", "different root")
        self.assertNotEqual(self.package(self.revision).returncode, 0)
        self.assertFalse((self.root / "packaged").exists())
        self.assertFalse((self.root / "env").exists())


class ReleaseWorkflowTests(unittest.TestCase):
    def exercise(self, states, create_exit):
        lines = (ROOT / ".github/workflows/release.yml").read_text().splitlines()
        start = lines.index("      - name: Publish verified package")
        script = "\n".join(line[10:] for line in lines[start+4:] if line.startswith("          "))
        self.assertIn("state=\"$(release_state)\"", script)
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "release").mkdir()
            (root / "downloads" / TAG).mkdir(parents=True)
            (root / "downloads" / TAG / "README.md").write_text("notes")
            (root / "release" / "circuit2dsp-0.10.0-rc.3.tar.gz").write_text("package")
            (root / "states").write_text("\n".join(states) + "\n")
            for name, body in {
                "git": f"echo {COMMIT}",
                "python3": (
                    "state=$(head -1 states); tail -n +2 states > remaining; mv remaining states; "
                    "printf '%s\\n' \"$state\"; test \"$state\" != error"
                ),
                "gh": f'printf "%s\\n" "$*" >> creates; exit {create_exit}',
            }.items():
                shim = root / name
                shim.write_text(f"#!/bin/bash\n{body}\n")
                shim.chmod(0o755)
            env = {**os.environ,"PATH": str(root) + ":" + os.environ["PATH"],
                   "RUNNER_TEMP": tmp, "RELEASE_TAG": TAG, "GITHUB_REPOSITORY": REPO}
            run = subprocess.run(["bash", "-e", "-o", "pipefail", "-c", script],
                                 cwd=root, env=env, capture_output=True, text=True, timeout=5)
            calls = (root / "creates").read_text().splitlines() if (root / "creates").exists() else []
        return run, calls

    def test_exact_existing_and_ambiguous_lookup_never_create(self):
        same, calls = self.exercise(["identical"], 17)
        self.assertEqual((same.returncode, calls), (0, []), same.stderr)
        invalid, calls = self.exercise(["error"], 0)
        self.assertNotEqual(invalid.returncode, 0)
        self.assertEqual(calls, [])

    def test_true_absence_creates_once_and_a_race_must_verify(self):
        normal, calls = self.exercise(["absent"], 0)
        self.assertEqual(normal.returncode, 0, normal.stderr)
        self.assertEqual(len(calls), 1)
        self.assertIn("--prerelease --latest=false", calls[0])
        proved, calls = self.exercise(["absent", "identical"], 17)
        self.assertEqual((proved.returncode, len(calls)), (0, 1), proved.stderr)
        refused, calls = self.exercise(["absent", "error"], 17)
        self.assertNotEqual(refused.returncode, 0)
        self.assertEqual(len(calls), 1)


if __name__ == "__main__":
    unittest.main()
