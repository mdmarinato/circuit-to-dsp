"""No-execution inspection of one narrowly supported native SPICE oscillator."""

from dataclasses import asdict
from hashlib import sha256
from math import isfinite
import re

from .ideal_self_sensing_sw import solve_values

TITLE = re.compile(r"[A-Za-z][A-Za-z0-9 _-]{0,79}")
IDENTIFIER = re.compile(r"[a-z][a-z0-9_]{0,23}", re.ASCII)
NODE = re.compile(r"[a-z0-9_]{1,24}", re.ASCII)
QUANTITY = re.compile(r"([0-9]{1,12}(?:\.[0-9]{1,12})?(?:e[+-]?[0-9]{1,2})?)(meg|[tgmkunpf])?")
SCALES = {None: 1, "t": 1e12, "g": 1e9, "meg": 1e6, "k": 1e3,
          "m": 1e-3, "u": 1e-6, "n": 1e-9, "p": 1e-12, "f": 1e-15}
MAX_BYTES = 2048


def is_candidate(raw):
    """Keep grounded two-resistor Schmitt profiles on their existing route."""
    if not 0 < len(raw) <= MAX_BYTES:
        return False
    cards = [row.lower().split() for row in raw.splitlines()[1:] if row.strip()]
    parts = [row for row in cards if row[0][:1] in (b"r", b"c", b"v", b"s")]
    capacitor_pairs = {tuple(row[1:3]) for row in parts if row[0].startswith(b"c")}
    return (any(len(row) >= 3 and row[0] == b".model" and
                re.fullmatch(rb"sw(?:\(.*)?", row[2]) for row in cards)
            and (any(len(row) >= 5 and row[0].startswith(b"s") and row[1:3] == row[3:5]
                     and tuple(row[1:3]) in capacitor_pairs
                     for row in parts)
                 or sorted(row[0][:1] for row in parts) == [b"c", b"r", b"s", b"v"]))


def _quantity(token, lo, hi):
    match = QUANTITY.fullmatch(token)
    if not match:
        raise ValueError("Expected an explicit unsigned SPICE number and known optional suffix.")
    value = float(match[1]) * SCALES[match[2]]
    if not isfinite(value) or not lo <= value <= hi:
        raise ValueError("Number is outside the self-sensing inspection range.")
    return value


def _contacts(row, roles):
    if any(not NODE.fullmatch(node) for node in row[1:1 + len(roles)]):
        raise ValueError("Invalid node name in contact list.")
    return dict(zip(roles, row[1:1 + len(roles)]))


def inspect(raw):
    if not 0 < len(raw) <= MAX_BYTES or b"\r" in raw.replace(b"\r\n", b"") or any(
        not 32 <= b <= 126 and b not in (9, 10, 13) for b in raw
    ):
        raise ValueError("Expected bounded ASCII native SPICE.")
    lines = raw.decode("ascii").splitlines()
    if not lines or not TITLE.fullmatch(lines[0]):
        raise ValueError("Expected a plain SPICE title on the first physical line.")
    entries = [(i, line.split()) for i, line in enumerate(lines[1:], 2) if line.strip()]
    if len(entries) != 7 or [t.lower() for t in entries[-1][1]] != [".end"]:
        raise ValueError("Expected exactly four components, one model, one transient card, and .end.")
    cards = {}
    for n, tokens in entries[:-1]:
        row = [t.lower() for t in tokens]
        ref = row[0]
        key = ref if ref.startswith(".") else ref[:1]
        if (key not in ("v", "r", "c", "s", ".model", ".tran") or key in cards
                or (not ref.startswith(".") and (len(ref) < 2 or not IDENTIFIER.fullmatch(ref)))):
            raise ValueError("Unexpected or conflicting SPICE card.")
        cards[key] = n, row
    lengths = {key: len(row) for key, (_, row) in cards.items() if key != ".model"}
    if lengths.pop("s", None) not in (6, 7) or lengths != {"v": 4, "r": 4, "c": 5, ".tran": 4}:
        raise ValueError("Unexpected SPICE card count or arity.")
    if ".model" not in cards:
        raise ValueError("A literal SW model is required.")
    device_rows = {k: cards[k][1] for k in ("v", "r", "c", "s")}
    v, r, c, s = (device_rows[k] for k in ("v", "r", "c", "s"))
    con = {k: _contacts(row, ("positive", "negative", "control_positive", "control_negative")
                        if k == "s" else ("positive", "negative")) for k, row in device_rows.items()}
    supply, ramp = v[1], c[1]
    if (len({supply, ramp, "0"}) != 3 or v[2] != "0" or c[2] != "0"
            or set(r[1:3]) != {supply, ramp} or s[1:5] != [ramp, "0", ramp, "0"]):
        raise ValueError("The switch branch must shunt and sense the capacitor node against the same return.")
    model = re.fullmatch(r"\.model ([a-z][a-z0-9_]{0,23}) sw(?: \(([^()]*)\)|\(([^()]*)\)| ([^()]*))",
                         " ".join(cards[".model"][1]))
    if not model or model[1] != s[5]:
        raise ValueError("Expected exactly the switch's own literal SW model.")
    fields = {}
    for entry in next(group for group in model.groups()[1:] if group is not None).split():
        key, sep, literal = entry.partition("=")
        if not sep or key in fields or key not in ("ron", "roff", "vt", "vh"):
            raise ValueError("Unexpected or repeated SW parameter.")
        fields[key] = literal
    if set(fields) != {"ron", "roff", "vt", "vh"}:
        raise ValueError("SW must explicitly define RON, ROFF, VT and VH.")
    vdd, rp, cap = _quantity(v[3], .1, 100), _quantity(r[3], 1, 1e8), _quantity(c[3], 1e-12, 1e-2)
    if not c[4].startswith("ic=") or (len(s) == 7 and s[6] != "off"):
        raise ValueError("Require an explicit capacitor IC and an unambiguous initially OFF switch.")
    initial = _quantity(c[4][3:], 0, vdd)
    ron, roff = (_quantity(fields[k], 1e-6, 1e12) for k in ("ron", "roff"))
    vt, vh = (_quantity(fields[k], 1e-6, vdd) for k in ("vt", "vh"))
    # No state hint can be used only outside the hysteresis band, where
    # the declared control voltage independently determines the OFF state.
    if len(s) == 6 and not initial < vt - vh:
        raise ValueError("Without an explicit OFF hint, IC must be strictly below the lower threshold.")
    tran = cards[".tran"][1]
    if tran[-1] != "uic":
        raise ValueError("Require an explicit UIC transient to preserve the capacitor initial state.")
    step, stop = (_quantity(x, 1e-12, 1e3) for x in tran[1:3])
    if step > stop:
        raise ValueError("Transient reporting step exceeds stop time.")
    timing = asdict(solve_values(raw, vdd, rp, cap, initial, ron, roff, vt, vh))
    return {
        "scope": "native_self_sensing_switch_inspection_only",
        "source_sha256": sha256(raw).hexdigest(),
        "source_format": "spice", "title": lines[0],
        "nodes": {"supply": supply, "observed": ramp, "return": "0"},
        "unloaded_assumption": "only the four supplied components are modeled",
        "components": {k: {"literal": lines[cards[k][0] - 1], "line": cards[k][0],
                           "reference": row[0], "contacts": con[k]}
                       for k, row in device_rows.items()},
        "model": {"name": model[1], "literal": lines[cards[".model"][0] - 1],
                  "ron_ohms": ron, "roff_ohms": roff, "vt_v": vt, "vh_v": vh},
        "startup": {"ic_v": initial, "state_hint": "off" if len(s) == 7 else None,
                    "effective_state": "off", "uic": True,
                    "reason": "explicit_off" if len(s) == 7 else "ic_below_lower_threshold"},
        "transient": {"literal": lines[cards[".tran"][0] - 1], "step_s": step, "stop_s": stop,
                      "executed": False},
        "ideal_analytical_timing": timing,
    }
