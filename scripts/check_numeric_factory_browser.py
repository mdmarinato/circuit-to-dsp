"""Run three existing KiCad Factory checks without exercising media paths."""
import argparse
from contextlib import ExitStack
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
from unittest.mock import patch

from scripts.check_factory_release import ROOT, check_source_identity, source_environment, source_state

CHECKS = (
    "check_kicad_units",
    "check_kicad_ports_browser",
    "check_kicad_spice_browser",
)


def run_guarded(check):
    blocked = []

    def deny(*args, **kwargs):
        blocked.append("Unexpected media path")
        raise AssertionError(blocked[-1])

    targets = (
        "wave.open", "wave.Wave_write.__init__", "wave.Wave_read.__init__",
        "app.synth_artifacts", "app.timer_pair_artifacts",
        "app.ConverterHandler.reply_circuit_example", "circuit2vult.circuitjs_oscillator._preview",
    )
    try:
        with ExitStack() as stack:
            for target in targets:
                stack.enter_context(patch(target, side_effect=deny))
            sys.argv = [f"scripts/{check}.py"]
            runpy.run_path(sys.argv[0], run_name="__main__")
    finally:
        # A server handler may catch a guard exception and turn it into a
        # response. Never let that be mistaken for an expected refusal.
        if blocked:
            raise AssertionError(f"Blocked {len(blocked)} unexpected media calls.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--out", type=Path, help="new evidence directory outside the checkout")
    group.add_argument("--guarded-worker", choices=CHECKS, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.guarded_worker:
        run_guarded(args.guarded_worker)
        return 0

    env = source_environment(ROOT)
    before = source_state(ROOT, env)
    if before["worktree_dirty"] is not False:
        parser.error("A verifiable clean checkout is required.")
    out = args.out.resolve()
    if args.out.is_symlink() or out.exists() or out.is_relative_to(ROOT.resolve()):
        parser.error("Choose a new directory outside the checkout.")
    out.mkdir()
    env["C2DSP_BROWSER"] = "chromium"
    env["NODE_OPTIONS"] = "--require=" + json.dumps(str(ROOT / "scripts/numeric_factory_browser_guard.cjs"))
    results = []
    for name in CHECKS:
        log = out / (name + ".log")
        with log.open("xb") as stream:
            try:
                proc = subprocess.run(
                    [sys.executable, "-m", "scripts.check_numeric_factory_browser", "--guarded-worker", name],
                    cwd=ROOT, env=env, stdout=stream, stderr=subprocess.STDOUT, timeout=240,
                )
                exit_code = proc.returncode
            except (OSError, subprocess.TimeoutExpired) as exc:
                stream.write(f"\nCheck interrupted: {exc}\n".encode())
                exit_code = -1
        results.append({"name":name, "exit":exit_code, "log":log.name,
                        "sha256":sha256(log.read_bytes()).hexdigest()})
        print(f"{name}: {'passed' if exit_code == 0 else 'failed'}", flush=True)
    identity = check_source_identity(before, source_state(ROOT, env))
    passed = all(result["exit"] == 0 for result in results) and identity["status"] == "passed"
    report = {"schema":"numeric-kicad-factory-browser-1",
              "scope":"three selected KiCad checks in Chromium, not Factory qualification",
              "complete_qualification":False, "status":"passed" if passed else "failed",
              "checks":results, "source_identity":identity}
    (out / "numeric-factory-browser.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
