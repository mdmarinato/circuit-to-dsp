"""Numerical CA-72 VCO-1 comparison using pinned libraries and a local test bench."""

import argparse
import ctypes
from hashlib import sha256
import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from scripts.check_ca72_vco_dependencies import PIN, run as audit

HISTORICAL_PIN = {
    **PIN,
    "board1-osc23.lib": "cf6240761edf18463edb617697363bd3354b64d55fd2e4fc3893970e802b6f0c",
    "board1-vco.lib": "6bce3921410c494a57c118c363a91a81a1b570ccc987e1ca7d0d29604548f7a9",
    "mm-devices.lib": "a9a5c3823b9a9fc6173c04917c15739607b3031429514c5aa9bf369f2e90ad9b",
}
LIBNGSPICE = Path("/usr/lib/x86_64-linux-gnu/libngspice.so.0.0.12")
LIBNGSPICE_SHA = "8b24e526865425243ee57efa9dcbdde99e7220393eb77a1ab863e849a2e0d761"
POLY_SHA = "3401deb0ee1cf58fac01f50d550b81b449374928e3117050a520d564072ed7f0"
TRACKING = "c6f93eb43fe488ebfc366cd5cd72334cebf3516ee4645b7305d857a2d8f0f567"
BENCH = """CA72 VCO1 R8 reconstructed numerical bench
{libraries}
.options temp=25 tnom=25 reltol=1e-4 abstol=1e-12 vntol=1e-6 method=gear maxord=2
vp vp 0 10
vn vn 0 -10
xrefs vp vn m5 m5 m4 mm_refs
rstring m5 vn 167
vkbd kbd 0 {kbd:.17g}
vbend bend 0 6.12
vtune tune 0 7.531473803315164
vmod mod 0 0
vext ext 0 0
vrng rng 0 {rng:.17g}
vwidth width 0 0
r12 bend sum 150k
r21 tune sum 560k
r27 kbd sum 51.1k
r32 mod sum 51.1k
r38 ext sum {external_kohm}k
r43 rng sum 15k
x1 sum pos sum ramp buf saw tri rect width vp vn m5 m4 mm_vco
+ r11=183.6307140684044 a8=0.13517804581320114 tc20=0.0035
+ pr1=43k pr40=43k pr44=390k pr39=100k pr35=100k pr2=910k pr13=6.2k pr22=4.7k
vhold hold 0 -2
shold ramp hold hctl 0 swhold
vhctl hctl 0 pwl(0 1 1u 1 1.001u 0)
.model swhold sw(vt=0.5 vh=0 ron={hold_ron} roff=1e14)
.end
"""
KEYS = (12, 24, 36)
MAX_ERROR_CENTS = 1.0
MIN_MUTANT_ERROR_CENTS = 10.0


def frequency(trace, stop):
    if (trace.ndim != 2 or trace.shape[1] != 2 or len(trace) < 200
            or not np.isfinite(trace).all()):
        raise ValueError("Invalid native transient.")
    t, ramp = trace.T
    if np.any(np.diff(t) <= 0) or t[-1] < .999 * stop:
        raise ValueError("Native run stopped early or repeated timestamps.")
    idx = np.flatnonzero((ramp[:-1] >= -2) & (ramp[1:] < -2))
    cross = t[idx] + (t[idx + 1] - t[idx]) * ((-2 - ramp[idx]) / (ramp[idx + 1] - ramp[idx]))
    if len(cross) < 7:
        raise ValueError("Insufficient falling crossings.")
    periods = np.diff(cross[2:7])
    swing = float(np.ptp(ramp[(t >= cross[2]) & (t <= cross[6])]))
    if not 3.0 <= swing <= 5.0:
        raise ValueError("Frequency cannot cover a collapsed or invalid ramp swing.")
    return {"hz": float(1 / periods.mean()), "ramp_vpp": swing,
            "crossings": len(cross), "periods_s": periods.tolist(),
            "completed_s": float(t[-1])}


def native(libraries, kbd, poly, *, historical=False, historical_resistor=False,
           octaves=2, publisher_hold=False, op_only=False, reset_hint=False):
    # Instantiate only pinned declarative libraries; control commands are authored here.
    template = BENCH
    if historical:
        template = "\n".join(line for line in template.split("\n") if not line.startswith("+ pr1="))
    if reset_hint:
        if not op_only:
            raise ValueError("Reset hint is for DC diagnostics only.")
        template = template.replace("\n.end\n", "\n.nodeset v(x1.rst)=-0.9\n.end\n")
    deck = template.format(hold_ron="1m" if publisher_hold else "1", libraries=libraries,
                           kbd=kbd, rng=-5 - octaves * .29889300906405364,
                           external_kohm=51.1 if historical_resistor else 50.5)
    spice = ctypes.CDLL(str(LIBNGSPICE))
    messages = []
    callback = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_void_p)

    @callback
    def collect(message, _ident, _user):
        messages.append(message.decode(errors="replace"))
        return 0

    if spice.ngSpice_Init(collect, *([None] * 6)):
        raise RuntimeError("Cannot initialize native simulator.")

    def cmd(command):
        if spice.ngSpice_Command(command.encode()):
            raise RuntimeError(f"Native command failed: {command}")

    with TemporaryDirectory(prefix="ca72-r8-") as directory:
        root = Path(directory)
        net, op, trace = (root / n for n in ("vco.cir", "op.tsv", "trace.tsv"))
        net.write_text(deck)
        try:
            module = root / "spice2poly.cm"
            module.write_bytes(poly)
            cmd(f"codemodel {module}")
            cmd(f"source {net}")
            cmd("set numdgt=16")
            cmd("op")
            if op_only:
                cmd("unset wr_singlescale")
                cmd(f"wrdata {op} v(ramp) i(vhold) @q.x1.q10[ic] i(v.x1.vexp)")
            else:
                cmd(f"wrdata {op} i(v.x1.vexp)")
            if not op.is_file():
                raise ValueError("Native operating point missing: " + "\n".join(messages[-20:]))
            values = np.loadtxt(op)
            if op_only and (values.shape != (8,) or not np.isfinite(values).all()):
                raise ValueError("Incomplete held operating point.")
            current = float(values[-1])
            if not 1e-8 <= current <= .001:
                raise ValueError(f"Timing current out of bounds: {current}")
            if op_only:
                return {"ramp_v": float(values[1]), "hold_a": float(values[3]),
                        "q10_a": float(values[5]), "i_exp_a": current,
                        "bench_sha256": sha256(deck.encode()).hexdigest()}
            estimated = 0.01e-6 * 3.9 / current
            stop, step = estimated * 10, estimated / 400
            cmd(f"tran {step:.17g} {stop:.17g} 0 {step:.17g}")
            cmd(f"wrdata {trace} v(ramp)")
            report = frequency(np.loadtxt(trace), stop)
        finally:
            cmd("destroy all")
            cmd("unset numdgt")
    return {**report, "i_exp_a": current, "bench_sha256": sha256(deck.encode()).hexdigest()}


def cents(actual, reference):
    return 1200 * math.log2(actual / reference)


def comparison(results, mutant_hz):
    low, high = results[KEYS[0]], results[KEYS[-1]]
    anchor_error = cents(high["hz"], high["publisher_hz"])
    return {
        "interval_error_cents": cents(high["hz"] / low["hz"], high["publisher_hz"] / low["publisher_hz"]),
        "wrong_one_volt_per_octave_delta_cents": cents(mutant_hz, high["hz"]),
        "absolute_high_point_error_cents": anchor_error,
        "passed": max(abs(p["error_cents"]) for p in results.values()) <= MAX_ERROR_CENTS
                  and abs(cents(mutant_hz, high["hz"])) >= MIN_MUTANT_ERROR_CENTS,
    }


def simulator_module(module):
    poly = module.read_bytes()
    if (sha256(poly).hexdigest() != POLY_SHA
            or sha256(LIBNGSPICE.read_bytes()).hexdigest() != LIBNGSPICE_SHA):
        raise ValueError("Unverified simulator library or polynomial module.")
    return poly


def pinned_libraries(root, pins):
    parts = []
    for name, digest in pins.items():
        content = (root / name).read_bytes()
        if sha256(content).hexdigest() != digest:
            raise ValueError(f"Changed input: {name}")
        parts.append(content.decode("utf-8"))
    return "\n".join(parts)


def tracking_points(root):
    upstream = (root / "vco1-tracking.json").read_bytes()
    if sha256(upstream).hexdigest() != TRACKING:
        raise ValueError("Unexpected publisher reference.")
    return json.loads(upstream)["points"]


def tracking(root):
    return {p["key"]: p for p in tracking_points(root) if p["range"] == "R8"}


def run(root, module):
    poly = simulator_module(module)
    audit(root)
    libraries = pinned_libraries(root, PIN)
    points = tracking(root)
    results = {}
    for key in KEYS:
        ref = points[key]
        result = native(libraries, ref["kbd_volts"], poly)
        error = cents(result["hz"], ref["hz"])
        results[key] = {**result, "publisher_hz": ref["hz"], "error_cents": error}
    mutant = native(libraries, 36 / 12, poly)
    return {"scope": "local numerical bench reconstruction, not publisher deck identity or conversion",
            "tracking_sha256": TRACKING, "ngspice_sha256": LIBNGSPICE_SHA,
            "spice2poly_sha256": POLY_SHA, "matches": results,
            "acceptance_limit_cents": MAX_ERROR_CENTS,
            "wrong_keyboard_held_out_point": mutant,
            **comparison(results, mutant["hz"])}


def revision_check(cases):
    """Require version match and the effect in both resistor-swap directions."""
    matched = ("historical", "current_with_legacy_r38")
    mismatched = ("current", "historical_with_current_r38")
    errors = {}
    for case in (*matched, *mismatched):
        rows = cases[case]
        if set(rows) != set(KEYS):
            return False
        errors[case] = [row["error_cents"] for row in rows.values()]
        if not all(math.isfinite(e) for e in errors[case]):
            return False
    return (all(abs(e) <= MAX_ERROR_CENTS for name in matched for e in errors[name])
            and all(e > MIN_MUTANT_ERROR_CENTS for name in mismatched for e in errors[name]))


def compare_revisions(root, old_root, module):
    poly = simulator_module(module)
    audit(root)
    libraries = pinned_libraries(root, PIN)
    old_libraries = pinned_libraries(old_root, HISTORICAL_PIN)
    points = tracking(root)
    if tracking(old_root) != points:
        raise ValueError("Historical tracking data differs.")
    cases = {}
    for name, historical, historical_resistor in (
        ("current", False, False),
        ("current_with_legacy_r38", False, True),
        ("historical", True, True),
        ("historical_with_current_r38", True, False),
    ):
        rows = {}
        for key in KEYS:
            ref = points[key]
            obs = native(old_libraries if historical else libraries, ref["kbd_volts"], poly,
                         historical=historical, historical_resistor=historical_resistor)
            rows[key] = {**obs, "publisher_hz": ref["hz"],
                         "error_cents": cents(obs["hz"], ref["hz"]),
                         "current_relative_error": obs["i_exp_a"] / ref["i_exp"] - 1}
        cases[name] = rows
    return {"scope": "historical simulator-reference replay only; no product export or hardware",
            "historical_revision": "c00f165bb1a5b847a032f0a00267aadb0bd6d340",
            "current_revision": "04f58b08d8c4029564e02a8b245419433e22a618",
            "r38_change_revision": "43458188802d13a604bacb29572e21ec5b5a1e77",
            "tracking_sha256": TRACKING, "ngspice_sha256": LIBNGSPICE_SHA,
            "spice2poly_sha256": POLY_SHA, "acceptance_limit_cents": MAX_ERROR_CENTS,
            "cases": cases, "passed": revision_check(cases)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data", type=Path)
    parser.add_argument("module", type=Path)
    parser.add_argument("--historical", type=Path, help="Pinned original reference-revision files.")
    args = parser.parse_args()
    report = (compare_revisions(args.data, args.historical, args.module)
              if args.historical else run(args.data, args.module))
    print(json.dumps(report, indent=2, allow_nan=False))
    raise SystemExit(0 if report["passed"] else 1)
