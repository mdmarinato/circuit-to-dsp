#!/usr/bin/env python3
"""Verify the owned leveler VST3's Wet persistence in real Ardour (Linux only)."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess

NAME = "C2tworeservoirleveler5160d68d"
UID = "2046504473616C638DD6606100000000"
LUA = Path(__file__).resolve().parent / "ardour_leveler"


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("ardlua", "scanner", "bundle", "out"):
        cli.add_argument(f"--{name}", type=Path, required=True)
    args = cli.parse_args()
    if platform.system() != "Linux" or platform.machine() != "x86_64":
        cli.error("This smoke is scoped to Linux x86-64.")
    ardlua, scanner, bundle = (
        p.resolve() for p in (args.ardlua, args.scanner, args.bundle)
    )
    if not all(p.is_file() and os.access(p, os.X_OK) for p in (ardlua, scanner)):
        cli.error("Use trusted, preprovisioned executable paths.")
    module = bundle / "Contents" / "x86_64-linux" / f"{NAME}.so"
    if bundle.name != f"{NAME}.vst3" or not module.is_file() or any(
        p.is_symlink() or not (p.is_dir() or p == module) for p in bundle.rglob("*")
    ):
        cli.error("Expected the trusted owned leveler bundle with its single Linux module.")
    out = args.out.resolve()
    if args.out.is_symlink() or out.exists() or out.is_relative_to(bundle):
        cli.error("Use a new output directory outside the supplied bundle.")
    out.mkdir()
    home = out / "home"
    vst = home / ".vst3"
    vst.mkdir(parents=True)
    staged = vst / bundle.name
    shutil.copytree(bundle, staged)
    env = dict(os.environ)
    for key in tuple(env):
        if key.startswith(("XDG_", "ARDOUR_VST", "VST3_", "VST_")):
            del env[key]
    env.update(HOME=str(home), VST3_PATH=str(vst), C2D_VST_ID=UID,
               C2D_SESSION_ROOT=str(out / "session"), TMPDIR=str(out / "tmp"))
    (out / "tmp").mkdir()
    for location in ("CONFIG_HOME", "CACHE_HOME", "DATA_HOME", "STATE_HOME", "CONFIG_DIRS",
                     "DATA_DIRS", "RUNTIME_DIR"):
        path = home / location.lower()
        path.mkdir(mode=0o700)
        env[f"XDG_{location}"] = str(path)

    def stage(name, command, markers=()):
        log = out / f"{name}.log"
        try:
            with log.open("wb") as stream:
                rc = subprocess.run(command, env=env, cwd=out, stdout=stream,
                                    stderr=subprocess.STDOUT, timeout=30).returncode
            found = log.read_text(errors="replace")
            ok = rc == 0 and all(re.search(pattern, found, re.M) for pattern in markers)
        except (OSError, subprocess.TimeoutExpired) as exc:
            with log.open("a") as stream:
                print(f"Stage did not complete: {exc}", file=stream)
            rc, ok = None, False
        return {"status": "passed" if ok else "failed", "exit": rc,
                "log": log.name, "sha256": sha256(log.read_bytes()).hexdigest()}

    checks = {}
    checks["scan"] = stage("scan", [scanner, "-f", "-v", staged],
                           (rf'<VST3Info uid="{UID}" name="{NAME}"',))
    checks["save"] = {"status": "not_run"}
    checks["reopen"] = {"status": "not_run"}
    if checks["scan"]["status"] == "passed":
        checks["save"] = stage("save", [ardlua, "-X", LUA / "save.lua"],
                               (r"^DUMMY_TRANSPORT_FRAMES [1-9][0-9]*$",
                                rf"^VST3_SAVED {UID} Wet 0\.25$"))
    session = out / "session" / "leveler.ardour"
    if checks["save"]["status"] == "passed" and session.is_file():
        checks["reopen"] = stage("reopen", [ardlua, "-X", LUA / "reopen.lua"],
                                 (rf"^VST3_REOPENED {UID} Wet 0\.25$",))
    ok = all(c["status"] == "passed" for c in checks.values())
    result = {
        "status": "passed" if ok else "failed",
        "qualification": "partial",
        "scope": "Ardour Lua engine, Dummy transport at 48 kHz, owned VST3 Wet save/reopen",
        "not_tested": ["editor", "render", "automation", "audio routing", "hardware",
                       "other DAWs, formats, operating systems or rates"],
        "uid": UID,
        "module_sha256": sha256((staged / module.relative_to(bundle)).read_bytes()).hexdigest(),
        "session_sha256": sha256(session.read_bytes()).hexdigest() if session.is_file() else None,
        "checks": checks,
    }
    (out / "receipt.json").write_text(json.dumps(result, indent=2) + "\n")
    print(f"Ardour session smoke: {result['status']} (partial qualification).")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
