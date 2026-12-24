#!/usr/bin/env python3
"""Verify the owned leveler VST3's Wet persistence in real Ardour (Linux only)."""

import argparse
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
from xml.etree import ElementTree as XML

NAME = "C2tworeservoirleveler5160d68d"
UID = "2046504473616C638DD6606100000000"
LUA = Path(__file__).resolve().parent / "ardour_leveler"


EPS = 1e-6
FRAMES = (1024, 2048, 3072)
TRACE = re.compile(r"^WET_TRACE ([0-9]+) ([0-9]+[.][0-9]{9}) ([0-9]+[.][0-9]{9})$")


def envelope_trace(log, mode):
    """Check fixed cursor probes without treating async reads as sample-exact."""
    if mode not in ("Play", "Off"):
        raise ValueError("Expected Play or Off trace.")
    markers = [line for line in log.splitlines() if line.startswith("WET_")]
    if len(markers) != len(FRAMES) + 1 or markers[-1] != f"WET_ENVELOPE {mode} {UID} 48000":
        raise ValueError("Expected three probes followed by one matching identity marker.")
    values = {}
    for expected, line in zip(FRAMES, markers[:-1]):
        match = TRACE.fullmatch(line)
        if not match:
            raise ValueError("Malformed control observation.")
        key, control, plugin = match.groups()
        frame, control, plugin = int(key), float(control), float(plugin)
        if frame != expected:
            raise ValueError("Unexpected, repeated, or reordered probe frame.")
        if not (0 <= control <= 1 and 0 <= plugin <= 1
                and math.isclose(control, plugin, abs_tol=EPS, rel_tol=0)):
            raise ValueError("Control and host VST3 values disagree.")
        values[frame] = plugin
    if mode == "Off":
        if any(abs(value - 1) > EPS for value in values.values()):
            raise ValueError("Off must retain the default value.")
    else:
        def curve(frame):
            return min(.75, .25 + .5 * frame / 2400)

        for frame in FRAMES:
            if not curve(frame) - EPS <= values[frame] <= curve(frame + 1024) + EPS:
                raise ValueError("Play is outside the forward one-block curve window.")
        if not values[1024] < values[2048] - EPS:
            raise ValueError("Play must rise between the mid-ramp probes.")
    return values


def check_envelope_snapshot(path):
    """Independently check the two persisted points in an empty 120 BPM session."""
    root = XML.parse(path).getroot()
    tempo = root.findall("./TempoMap/Tempos/Tempo")
    if (root.get("sample-rate") != "48000" or root.findall("./Sources/Source")
            or len(tempo) != 1 or any(tempo[0].get(k) != v for k, v in {
                "type": "Constant", "sclock": "0", "npm": "120", "note-type": "4"
            }.items())):
        raise ValueError("Expected an empty 48 kHz session at constant 120 BPM.")
    route, = root.findall("./Routes/Route[@name='WetEnvelope']")
    if route.findall("./IO[@direction='Input']/Port/Connection"):
        raise ValueError("Expected a disconnected WetEnvelope input.")
    plugin, = route.findall("./Processor[@type='vst3']")
    if plugin.get("unique-id") != UID:
        raise ValueError("Wrong VST3 class.")
    for direction in ("Input", "Output"):
        channels, = plugin.findall(f"./Configured{direction}/Channels")
        if (channels.get("type"), channels.get("count")) != ("audio", "1"):
            raise ValueError("Expected mono VST3 input and output.")
    wet, = plugin.findall("./Controllable[@name='Wet']")
    lane, = plugin.findall(
        f"./Automation/AutomationList[@automation-id='parameter-{wet.get('parameter')}']")
    # At 120 BPM and 48 kHz, 192 ticks / 1920 ticks per quarter == 2400 frames.
    if (lane.get("state") != "Off" or lane.get("time-domain") != "BeatTime"
            or lane.get("interpolation-style") != "Linear"
            or (lane.findtext("events") or "").split() != ["b0", "0.25", "b192", "0.75"]):
        raise ValueError("Expected the two saved Wet points at frames 0 and 2400.")


NUMERIC_CASES = ((48000, "active"), (48000, "host-bypass"), (44100, "active"), (96000, "active"))


def numeric_trace(log, phase, rate, mode, *, pattern=False):
    lines = [line.split() for line in log.splitlines() if line.startswith("C2D_NUMERIC ")]
    if (len(lines) != 1 or len(lines[0]) != (9 if pattern else 7)
            or lines[0][:4] != ["C2D_NUMERIC", phase, mode, str(rate)]):
        raise ValueError("Expected one numerical observation for the declared Ardour case.")
    count, low, high = (int(lines[0][4]), float(lines[0][5]), float(lines[0][6]))
    if not (8192 <= count <= 1_000_000 and -1 <= low <= high <= 1):
        raise ValueError("Missing, nonfinite or implausible numerical probe values.")
    if pattern:
        frames, mismatches = map(int, lines[0][7:])
        if not (64 <= frames <= 8192 and 0 <= mismatches <= frames and -1 <= low < high <= 1):
            raise ValueError("Invalid nonconstant numerical probe block.")
        if mode == "active" and rate == 48000:
            if not (mismatches >= frames * 0.75 and low < 0 < high):
                raise ValueError("The enabled 48 kHz path did not process the signed probe.")
        elif mismatches != 0 or (low, high) != (-0.5, 0.5):
            raise ValueError("Bypass changed samples or their order in the signed probe.")
        return {"cumulative_probe_frames": count, "last_block_min": low,
                "last_block_max": high, "block_frames": frames, "sample_mismatches": mismatches}
    # The exact, representable input is 0.5. At 48 kHz the enabled plugin
    # must apply the leveler; both host bypass and internal off-rate bypass
    # must preserve it. This checks a DC probe, not full DSP parity.
    if mode == "active" and rate == 48000:
        if not (0.1 < low <= high < 0.4):
            raise ValueError("Enabled 48 kHz DSP did not differ from bypass.")
    elif not (low == high == 0.5):
        raise ValueError("Bypass did not preserve the test value.")
    return {"cumulative_probe_frames": count, "last_block_min": low, "last_block_max": high}


def verify_numeric_snapshot(path, mode, rate):
    root = XML.parse(path).getroot()
    route = root.find(f"./Routes/Route[@name='LevelerProbe']")
    if route is None or root.get("sample-rate") != str(rate) or root.findall("./Sources/Source"):
        raise ValueError("Expected the owned numerical test route with no media.")
    plugins = [p for p in route.findall("./Processor") if p.get("type") in ("luaproc", "vst3")]
    if [(p.get("type"), p.get("name"), p.get("active")) for p in plugins] != [
        ("luaproc", "C2D Numeric Source", "1"),
        ("vst3", NAME, "1" if mode == "active" else "0"),
        ("luaproc", "C2D Numeric Sink", "1"),
    ] or plugins[1].get("unique-id") != UID:
        raise ValueError("The saved processor chain or host enable state changed.")


def module_identity(module):
    """Return digest and file identity for a single regular Linux module."""
    import stat

    before = module.lstat()
    if not stat.S_ISREG(before.st_mode):
        raise ValueError("Expected regular VST3 module.")
    digest = sha256(module.read_bytes()).hexdigest()
    after = module.lstat()
    fields = ("st_dev", "st_ino", "st_size", "st_mtime_ns", "st_ctime_ns")
    if any(getattr(before, f) != getattr(after, f) for f in fields):
        raise ValueError("VST3 module changed while hashing.")
    return digest, before.st_dev, before.st_ino


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("ardlua", "scanner", "bundle", "out"):
        cli.add_argument(f"--{name}", type=Path, required=True)
    cli.add_argument("--wet-play-off", action="store_true",
                     help="Also test Wet automation control reads in empty Dummy sessions.")
    cli.add_argument("--numeric-rate-probe", action="store_true",
                     help="Measure an in-memory DC probe at three rates before and after reopening.")
    cli.add_argument("--numeric-pattern", action="store_true",
                     help="Use a signed eight-value sequence instead of DC in the numeric probe.")
    cli.add_argument("--module-sha256",
                     help="Require this independently recorded SHA-256 before launching Ardour.")
    args = cli.parse_args()
    if args.numeric_pattern and not args.numeric_rate_probe:
        cli.error("--numeric-pattern requires --numeric-rate-probe.")
    if args.module_sha256 is not None and not re.fullmatch("[0-9a-f]{64}", args.module_sha256):
        cli.error("Use a 64-character lowercase hexadecimal module digest.")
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
    try:
        source_digest, _, _ = module_identity(module)
    except (OSError, ValueError) as exc:
        cli.error(str(exc))
    if args.module_sha256 is not None and args.module_sha256 != source_digest:
        cli.error("Input VST3 module SHA-256 differs from the declared digest.")
    out = args.out.resolve()
    if args.out.is_symlink() or out.exists() or out.is_relative_to(bundle):
        cli.error("Use a new output directory outside the supplied bundle.")
    out.mkdir()
    home = out / "home"
    vst = home / ".vst3"
    vst.mkdir(parents=True)
    staged = vst / bundle.name
    shutil.copytree(bundle, staged)
    staged_module = staged / module.relative_to(bundle)
    baseline = module_identity(staged_module)
    if source_digest != baseline[0]:
        cli.error("Staged VST3 module SHA-256 differs from the input digest.")
    digest, device, inode = baseline
    env = dict(os.environ)
    for key in tuple(env):
        if key.startswith(("XDG_", "ARDOUR_VST", "VST3_", "VST_")):
            del env[key]
    env.update(HOME=str(home), VST3_PATH=str(vst), C2D_VST_ID=UID,
               C2D_SESSION_ROOT=str(out / "session"), TMPDIR=str(out / "tmp"))
    env.update(C2D_MODULE_CHECK=str(LUA / "require_staged_module.lua"),
               C2D_MODULE_PATH=str(staged_module),
               C2D_MODULE_SHA256=digest,
               C2D_MODULE_DEVICE=f"{os.major(device):x}:{os.minor(device):x}",
               C2D_MODULE_INODE=str(inode))
    (out / "tmp").mkdir()
    for location in ("CONFIG_HOME", "CACHE_HOME", "DATA_HOME", "STATE_HOME", "CONFIG_DIRS",
                     "DATA_DIRS", "RUNTIME_DIR"):
        path = home / location.lower()
        path.mkdir(mode=0o700)
        env[f"XDG_{location}"] = str(path)

    def stage(name, command, markers=(), *, overlay=None, verify=None):
        log = out / f"{name}.log"
        rc = None
        mapping_marker = f"VST3_MODULE_MAPPED {digest}"
        try:
            if module_identity(staged_module) != baseline:
                raise ValueError("Staged VST3 artifact changed before this stage.")
            with log.open("wb") as stream:
                rc = subprocess.run(command, env=env | (overlay or {}), cwd=out, stdout=stream,
                                    stderr=subprocess.STDOUT, timeout=30).returncode
            found = log.read_text(errors="replace")
            ok = rc == 0 and all(re.search(pattern, found, re.M) for pattern in markers)
            if module_identity(staged_module) != baseline:
                raise ValueError("Staged VST3 artifact changed after this stage.")
            if command[0] == ardlua and found.splitlines().count(mapping_marker) != 1:
                ok = False
            if ok and verify:
                verify(found)
        except (OSError, subprocess.TimeoutExpired, ValueError, XML.ParseError) as exc:
            with log.open("a") as stream:
                print(f"Stage did not complete: {exc}", file=stream)
            ok = False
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
    if args.wet_play_off:
        extra = ("envelope_save", "wet_play_1", "wet_play_2", "wet_play_3", "wet_off")
        checks.update({name: {"status": "not_run"} for name in extra})
        if checks["reopen"]["status"] == "passed":
            command = [ardlua, "-X", LUA / "envelope.lua"]
            folder = out / "envelope"
            snapshot = folder / "leveler.ardour"
            checks["envelope_save"] = stage(
                "envelope_save", command, (rf"^WET_ENVELOPE Save {UID} 48000$",),
                overlay={"C2D_SESSION_ROOT": str(folder), "C2D_ENVELOPE_MODE": "Save"},
                verify=lambda _log: check_envelope_snapshot(snapshot))
            if checks["envelope_save"]["status"] == "passed":
                reference = sha256(snapshot.read_bytes()).hexdigest()
                for name in extra[1:]:
                    mode = "Off" if name == "wet_off" else "Play"
                    case = out / name
                    shutil.copytree(folder, case)

                    def verify(log):
                        envelope_trace(log, mode)
                        if any(sha256(path.read_bytes()).hexdigest() != reference
                               for path in (snapshot, case / snapshot.name)):
                            raise ValueError("Probe unexpectedly changed a session snapshot.")

                    checks[name] = stage(
                        name, command,
                        overlay={"C2D_SESSION_ROOT": str(case), "C2D_ENVELOPE_MODE": mode},
                        verify=verify)
    numeric = {}
    if args.numeric_rate_probe:
        data = out / "numeric-data"
        shutil.copytree(LUA / "numeric_dsp", data / "scripts")
        if args.numeric_pattern:
            # Ardour's restricted DSP interpreter lacks getenv. Stage the
            # owned scripts with a literal, not code or data from a project.
            for name in ("source.lua", "sink.lua"):
                script = data / "scripts" / name
                original = script.read_text()
                marker = "false -- C2D_PATTERN"
                if original.count(marker) != 1:
                    raise ValueError(f"Expected one probe marker in {name}.")
                script.write_text(original.replace(marker, "true -- C2D_PATTERN"))
        command = [ardlua, "-X", LUA / "numeric.lua"]
        for rate, mode in NUMERIC_CASES:
            case = f"numeric_{rate}_{mode}"
            case_dir = out / case
            snapshot = case_dir / "leveler.ardour"
            overlay = {"ARDOUR_DATA_PATH": str(data), "C2D_SESSION_ROOT": str(case_dir),
                       "C2D_NUMERIC_MODE": mode, "C2D_NUMERIC_RATE": str(rate),
                       "C2D_NUMERIC_PATTERN": "1" if args.numeric_pattern else "0"}
            for phase in ("save", "reopen"):
                step = f"{case}_{phase}"
                checks[step] = {"status": "not_run"}
                if checks["reopen"]["status"] != "passed" or (
                        phase == "reopen" and checks[f"{case}_save"]["status"] != "passed"):
                    continue
                saved_digest = sha256(snapshot.read_bytes()).hexdigest() if phase == "reopen" else None

                def verify(log):
                    values = numeric_trace(log, phase, rate, mode, pattern=args.numeric_pattern)
                    verify_numeric_snapshot(snapshot, mode, rate)
                    actual_digest = sha256(snapshot.read_bytes()).hexdigest()
                    if saved_digest is not None and actual_digest != saved_digest:
                        raise ValueError("Reopening altered the saved snapshot.")
                    numeric[step] = values | {"snapshot_sha256": actual_digest}

                checks[step] = stage(step, command, overlay=overlay | {"C2D_NUMERIC_PHASE": phase},
                                     verify=verify)
    ok = all(c["status"] == "passed" for c in checks.values())
    result = {
        "status": "passed" if ok else "failed",
        "qualification": "partial",
        "scope": "Ardour Lua engine, Dummy transport at 48 kHz, owned VST3 Wet save/reopen",
        "not_tested": ["editor", "render", "automation", "audio routing", "hardware",
                       "other DAWs, formats, operating systems or rates"],
        "uid": UID,
        "sample_rate": 48000,
        "channels": 1,
        "module_sha256": digest,
        "expected_module_sha256": args.module_sha256,
        "module_binding": "staged executable mapping checked in every Ardour Lua stage",
        "session_sha256": sha256(session.read_bytes()).hexdigest() if session.is_file() else None,
        "checks": checks,
    }
    if args.wet_play_off:
        result["envelope_sha256"] = (sha256((out / "envelope" / "leveler.ardour").read_bytes()).hexdigest()
                                     if checks["envelope_save"]["status"] == "passed" else None)
        result["scope"] += "; Wet envelope persistence and host-visible Play/Off observations"
        result["not_tested"][2] = "automation effect on rendered audio or sample-accurate timing"
    if args.numeric_rate_probe:
        result["numeric_rate_probe"] = numeric
        signal = "signed sequence" if args.numeric_pattern else "DC"
        result["scope"] += f"; in-memory mono {signal} probe before/after reopen at 44.1/48/96 kHz"
        result["not_tested"].remove("audio routing")
        result["not_tested"][-1] = "other DAWs, formats, operating systems, or signal paths"
    (out / "receipt.json").write_text(json.dumps(result, indent=2) + "\n")
    print(f"Ardour session smoke: {result['status']} (partial qualification).")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
