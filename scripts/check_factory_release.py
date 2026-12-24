"""Run the self-contained factory qualification and keep its separate evidence."""
import argparse
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
CHECKS=(
    ("topology", ("scripts/check_kicad_pins.py",)),
    ("attenuator_topology", ("-m","unittest","discover","-s","tests","-p","test_kicad_attenuator.py")),
    ("attenuator_model", ("-m","unittest","discover","-s","tests","-p","test_attenuator_model.py")),
    ("attenuator_cli", ("-m","unittest","discover","-s","tests","-p","test_attenuator_cli.py")),
    ("circuitjs_oscillator", ("-m","unittest","discover","-s","tests","-p","test_circuitjs_oscillator.py")),
    ("compressor", ("scripts/check_factory_compressor.py",)),
    ("drive", ("scripts/check_factory_drive.py",)),
    ("leveler", ("scripts/check_factory_leveler.py",)),
    ("native_leveler", ("-m","unittest","discover","-s","tests","-p","test_kicad_leveler_cli.py")),
    ("compressor_plugin_source", ("-m","unittest","discover","-s","tests","-p","test_compressor_plugin.py")),
    ("leveler_plugin_source", ("-m","unittest","discover","-s","tests","-p","test_leveler_plugin.py")),
    ("schmitt_plugin_source", ("-m","unittest","discover","-s","tests","-p","test_schmitt_plugin.py")),
    ("timer_pair", ("scripts/check_factory_timer_pair.py",)),
    ("uploads", ("-m","unittest","discover","-s","tests","-p","test_*_upload.py")),
    ("raster", ("-m","unittest","discover","-s","tests","-p","test_passive_scan.py")),
    ("feedback", ("-m","unittest","discover","-s","tests","-p","test_active_feedback.py")),
)
BROWSER_CHECKS=(
    ("instruments_and_fx", ("scripts/check_synth_browser.py",)),
    ("plugin_handoff", ("scripts/check_plugin_handoff.py",)),
    ("circuitjs_oscillator", ("scripts/check_circuitjs_import.py",)),
    ("attenuator_topology", ("scripts/check_attenuator_browser.py",)),
    ("native_timer_pair", ("scripts/check_kicad_timer_browser.py",)),
    ("leveler_local_wav", ("scripts/check_leveler_wav_browser.py",)),
    ("dynamics_native_rate_wav", ("scripts/check_dynamics_rate_browser.py",)),
    ("loaded_divider", ("scripts/check_loaded_divider_browser.py",)),
    ("generated_audio_ab", ("scripts/check_generated_ab_browser.py",)),
    ("native_leveler", ("scripts/check_kicad_leveler_browser.py",)),
    ("drive_local_wav", ("scripts/check_drive_wav_browser.py",)),
    ("native_rheostat", ("scripts/check_rheostat_browser.py",)),
    ("native_kicad_units", ("scripts/check_kicad_units.py",)),
    ("native_kicad_ports", ("scripts/check_kicad_ports_browser.py",)),
    ("kicad_style_spice", ("scripts/check_kicad_spice_browser.py",)),
    ("rc_review", ("scripts/check_scan_autofill.py",)),
    ("rlc_review", ("scripts/check_rlc_scan_review.py",)),
    ("active_review", ("scripts/check_active_feedback.py",)),
)


def source_environment(root):
    local_vars = subprocess.check_output(
        ["git", "rev-parse", "--local-env-vars"], cwd=root,
        stderr=subprocess.STDOUT, timeout=30,
    ).decode("ascii").splitlines()
    if not local_vars or any(not re.fullmatch(r"GIT_[A-Z0-9_]+", name) for name in local_vars):
        raise ValueError("Git did not report its repository-local environment variables.")
    names = set(local_vars)
    return {name: value for name, value in os.environ.items() if name not in names}


def unknown_source(exc):
    return {"git_head": None, "git_tree": None, "worktree_dirty": None, "error": str(exc)}


def source_state(root, env=None):
    """Identify the exact Git input and fail closed if Git cannot describe it."""
    try:
        expected_root = root.resolve(strict=True)
        if env is None:
            env = source_environment(expected_root)

        def git(*args):
            return subprocess.check_output(
                ["git", *args], cwd=expected_root, env=env,
                stderr=subprocess.STDOUT, timeout=30,
            )

        toplevel = Path(os.fsdecode(git("rev-parse", "--show-toplevel").removesuffix(b"\n")))
        if toplevel.resolve(strict=True) != expected_root:
            raise ValueError("Git does not identify the tested directory as its worktree root.")
        entries = git("ls-files", "-v", "-z").split(b"\0")
        if any(entry[:1] == b"S" or entry[:1].islower() for entry in entries):
            raise ValueError("The Git index hides tracked files with skip-worktree or assume-unchanged.")
        head = git("rev-parse", "--verify", "HEAD^{commit}").decode("ascii").strip()
        tree = git("rev-parse", "--verify", f"{head}^{{tree}}").decode("ascii").strip()
        dirty = bool(git("status", "--porcelain=v1", "--untracked-files=normal",
                         "--ignore-submodules=none"))
        if any(not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", oid) for oid in (head, tree)):
            raise ValueError("Invalid Git object identity.")
        if git("rev-parse", "--verify", "HEAD^{commit}").decode("ascii").strip() != head:
            raise ValueError("HEAD changed while sampling source identity.")
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        return unknown_source(exc)
    return {"git_head": head, "git_tree": tree, "worktree_dirty": dirty}


def check_source_identity(before, after):
    if "error" in before or (after is not None and "error" in after):
        reason = "Git could not verify the source identity."
    elif before["worktree_dirty"]:
        reason = "The worktree was not clean before qualification."
    elif after is None:
        reason = "No final source identity was observed."
    elif after["worktree_dirty"]:
        reason = "The worktree was not clean after qualification."
    elif before != after:
        reason = "The commit or tree changed during qualification."
    else:
        reason = None
    return {"name": "source_identity", "status": "failed" if reason else "passed",
            "before": before, "after": after, **({"reason": reason} if reason else {})}


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out",type=Path,required=True,help="new evidence directory")
    cli.add_argument("--browser",choices=("chromium","firefox","both","none"),default="chromium")
    args=cli.parse_args()
    out=args.out.resolve()
    if args.out.is_symlink() or out.exists():
        cli.error("Choose a new output directory.")
    if not out.parent.is_dir():
        cli.error("Create the parent directory before running this check.")
    try:
        run_env=source_environment(ROOT)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        run_env=None
        before=unknown_source(exc)
    else:
        before=source_state(ROOT,run_env)
    root=ROOT.resolve()
    if out.is_relative_to(root):
        if run_env is None:
            cli.error("Cannot verify an in-checkout evidence location without Git. Choose a directory outside the checkout.")
        try:
            # A trailing slash also tests directory-only ignore rules, even
            # though the candidate directory does not exist yet.
            ignored=subprocess.run(
                ["git","check-ignore","--quiet","--",out.relative_to(root).as_posix()+"/"],
                cwd=root,env=run_env,capture_output=True,timeout=30,
            )
        except (OSError,subprocess.SubprocessError):
            cli.error("Cannot check the evidence location. Choose an ignored directory or a directory outside the checkout.")
        if ignored.returncode != 0:
            cli.error("Choose an ignored evidence directory or a directory outside the checkout.")
    out.mkdir()
    checks=[]
    def run(name,command,env=None, executable=sys.executable):
        log=out/(name+".log")
        with log.open("xb") as stream:
            try:
                proc=subprocess.run([executable,*command],cwd=ROOT,env=run_env if env is None else env,
                                    stdout=stream,stderr=subprocess.STDOUT,timeout=240)
                rc=proc.returncode
            except (OSError,subprocess.TimeoutExpired) as exc:
                stream.write(("\nCheck interrupted: "+str(exc)+"\n").encode())
                rc=-1
        status="passed" if rc==0 else "failed"
        checks.append({"name":name,"status":status,"exit":rc,"log":log.name})
        print(f"{name}: {status}",flush=True)

    engines=("chromium","firefox") if args.browser=="both" else (() if args.browser=="none" else (args.browser,))
    can_run=run_env is not None and before["worktree_dirty"] is False
    if can_run:
        for name,command in CHECKS:
            run(name,command)
        run("keyboard_startup",("--test","tests/test_schmitt_keys.cjs"),executable="node")
        run("dynamics_wav",("--test","tests/test_compressor_wav.cjs","tests/test_drive_wav.cjs"),executable="node")
        run("matrix",("scripts/check_factory_matrix.py","--probe-raster","--verify-vult",
                      "--report",str(out/"coverage.json")))
        if (out/"coverage.json").exists():
            data=json.loads((out/"coverage.json").read_text())
            count=Counter(r["local_ocr_probe"]["stage"] for r in data["rows"] if "local_ocr_probe" in r)
            status=("failed" if count.get("draft_mismatch",0) else
                    "not_run" if count.get("not_run",0) else "passed")
            checks.append({"name":"raster_probe_correctness","status":status,
                           "observations":dict(count)})
        for engine in engines:
            env={**run_env,"C2DSP_BROWSER":engine,"C2DSP_SCHMITT_MODE":"live+offline"}
            for name,command in BROWSER_CHECKS:
                # Transport qualification needs a working audio clock; Firefox
                # headless runners without a media sink are not qualified here.
                if engine=="firefox" and name in {"generated_audio_ab","loaded_divider"}:
                    continue
                run(engine+"_"+name,command,env)
    else:
        engines=()
    identity=check_source_identity(before,source_state(ROOT,run_env) if can_run else None)
    checks.append(identity)
    print(f"source_identity: {identity['status']}",flush=True)
    files={file.name:sha256(file.read_bytes()).hexdigest() for file in sorted(out.iterdir())}
    ok=all(row["status"]=="passed" for row in checks)
    result={
        "schema_version":1,
        "scope":"factory profiles and authored/corroborated inputs only; not a stable release certification",
        "git_head":before["git_head"],
        "git_tree":before["git_tree"],
        "worktree_dirty":before["worktree_dirty"],
        "browser_requested":args.browser,
        "browser_engines_run":list(engines),
        "status":("passed" if ok else "failed") if engines else ("software_only" if ok else "failed"),
        "excluded":["general camera/photo conversion","hardware or plugin validation",
                    "full catalog and third-party Monotron fixtures","VPS/publication"],
        "checks":checks,
        "sha256":files,
    }
    with (out/"qualification.json").open("x") as file:
        json.dump(result,file,indent=2)
        file.write("\n")
    print(f"Qualification: {result['status']}",flush=True)
    return 0 if ok else 1


if __name__=="__main__":
    sys.exit(main())
