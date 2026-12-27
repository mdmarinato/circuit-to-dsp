"""Run a numeric-only Plaits engine probe from an external pinned checkout."""

import argparse
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
from tempfile import TemporaryDirectory

UPSTREAM = "f4cfa7697095a28d292bff758beb51deb49b5a86"
STMLIB = "e3bd7c9cc00e4364166f9905c0509b6ffd0535ec"
SOURCES = (
    "plaits/dsp/engine/bass_drum_engine.cc",
    "plaits/resources.cc",
    "stmlib/dsp/units.cc",
    "stmlib/utils/random.cc",
)
FLAGS = (
    "-std=c++14", "-O2", "-DTEST", "-ffp-contract=off",
    "-fdata-sections", "-ffunction-sections", "-Wl,--gc-sections",
)
HERE = Path(__file__).resolve().parent


def git(repo, *args):
    return subprocess.check_output(["git", "-C", repo, *args], text=True, timeout=30).strip()


def ensure_source(repo, revision):
    if Path(git(repo, "rev-parse", "--show-toplevel")).resolve() != repo:
        raise ValueError(f"Expected an independent Git checkout: {repo.name}")
    if git(repo, "rev-parse", "HEAD") != revision:
        raise ValueError(f"Wrong {repo.name} revision; expected {revision}.")
    if git(repo, "status", "--porcelain", "--untracked-files=all", "--ignore-submodules=none"):
        raise ValueError(f"Use a clean checkout: {repo.name}.")


def measure(upstream, compiler):
    if sys.platform != "linux":
        raise ValueError("This headless harness requires the Linux linker.")
    ensure_source(upstream, UPSTREAM)
    ensure_source(upstream / "stmlib", STMLIB)
    if git(upstream, "ls-tree", "HEAD", "stmlib").split() != [
        "160000", "commit", STMLIB, "stmlib",
    ]:
        raise ValueError("Upstream stmlib gitlink differs from the pinned dependency.")
    environment = {**os.environ, "LC_ALL": "C"}
    version = subprocess.check_output([compiler, "--version"], env=environment, text=True,
                                      timeout=15).splitlines()[0]
    with TemporaryDirectory(prefix="c2d-plaits-probe-") as directory:
        binary = Path(directory) / "probe"
        subprocess.run([compiler, *FLAGS, "-I", upstream,
                        HERE / "plaits_engine_probe.cc", *(upstream / name for name in SOURCES),
                        "-o", binary], env=environment, check=True, timeout=120)
        process = subprocess.run([binary], cwd=directory, env=environment,
                                 check=True, capture_output=True, timeout=15)
        repeat = subprocess.check_output([binary], cwd=directory, env=environment, timeout=15)
        if repeat != process.stdout:
            raise ValueError("Numeric report changed between fresh processes.")
        result = json.loads(process.stdout)
        if result.get("passed") is not True:
            raise ValueError("Engine probe did not meet its qualification gates.")
    return {
        "schema_version": 1,
        "scope": "one upstream Plaits DSP engine; not full firmware, hardware, or plugin",
        "upstream_sha": UPSTREAM, "stmlib_sha": STMLIB,
        "compiled_upstream_sources": list(SOURCES),
        "host": f"{platform.system()} {platform.machine()}",
        "compiler": version, "compiler_flags": list(FLAGS),
        "dsp_nominal_sample_rate_hz": 48000,
        "fresh_process_summary_equal": True,
        "metrics": result,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--upstream", type=Path, required=True, help="clean pinned external checkout")
    parser.add_argument("--compiler", default="c++", help="C++ compiler executable (default: c++)")
    args = parser.parse_args()
    try:
        result = measure(args.upstream.resolve(), args.compiler)
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        parser.exit(1, f"Plaits probe: {error}\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
