"""Offline numerical receipt for a single-node, finite-resistance ideal SW oscillator."""

from argparse import ArgumentParser
from dataclasses import asdict, dataclass
from hashlib import sha256
import json
from math import isfinite, log1p
from pathlib import Path
import re

PROFILE = "c2d.ideal_self_sensing_sw.v1"
MAX_BYTES = 1024
DECIMAL = re.compile(r"[0-9]{1,10}(?:\.[0-9]{1,10})?(?:e[+-]?[0-9]{1,2})?", re.ASCII)
RECORDS = {
    "port": (("output", "OUT", "0", "unloaded"), 0),
    "supply": (("VDD", "0"), 1),
    "pullup": (("VDD", "OUT"), 1),
    "capacitor": (("OUT", "0"), 2),
    "switch": (("ideal_hysteretic", "OUT", "0", "OUT", "0", "off"), 4),
}


@dataclass(frozen=True)
class SelfSensingReceipt:
    profile: str
    source_sha256: str
    initial_v: float
    lower_v: float
    upper_v: float
    off_equilibrium_v: float
    on_equilibrium_v: float
    off_tau_s: float
    on_tau_s: float
    first_close_s: float
    first_reopen_s: float
    charge_s: float
    discharge_s: float
    period_s: float
    frequency_hz: float


def _number(token, low, high):
    if not DECIMAL.fullmatch(token):
        raise ValueError("Expected a decimal SI value.")
    value = float(token)
    if not isfinite(value) or not low <= value <= high:
        raise ValueError("Parameter outside the numerical profile range.")
    return value


def solve(raw: bytes) -> SelfSensingReceipt:
    """Verify explicit boundary and all contacts before solving transition times."""
    if not 0 < len(raw) <= MAX_BYTES or any(
        not 32 <= byte <= 126 and byte not in (9, 10, 13) for byte in raw
    ):
        raise ValueError("Expected a small ASCII self-sensing switch profile.")
    rows = [line.split() for line in raw.decode("ascii").splitlines() if line.strip()]
    if len(rows) != 1 + len(RECORDS) or rows[0] != [PROFILE]:
        raise ValueError("Expected the self-sensing switch marker and exactly five records.")
    args = {}
    for key, *tail in rows[1:]:
        if key not in RECORDS or key in args:
            raise ValueError("Unknown or duplicate self-sensing switch record.")
        contacts, n = RECORDS[key]
        if tuple(tail[:len(contacts)]) != contacts or len(tail) != len(contacts) + n:
            raise ValueError(f"Wrong contacts, boundary, state, or parameters on {key}.")
        args[key] = tail[len(contacts):]
    vdd, = (_number(x, .1, 100) for x in args["supply"])
    rp, = (_number(x, 1, 1e8) for x in args["pullup"])
    c, initial = (_number(args["capacitor"][0], 1e-12, 1e-2),
                  _number(args["capacitor"][1], 0, vdd))
    ron, roff = (_number(x, 1e-6, 1e12) for x in args["switch"][:2])
    vt, vh = (_number(x, 1e-6, vdd) for x in args["switch"][2:])
    return solve_values(raw, vdd, rp, c, initial, ron, roff, vt, vh)


def solve_values(raw, vdd, rp, c, initial, ron, roff, vt, vh):
    """Calculate timing from already range-checked, pin-verified ideal parameters."""
    low, high = vt - vh, vt + vh
    if not (ron < roff and 0 < low < high < vdd and initial < high):
        raise ValueError("Invalid SW thresholds, resistances, or initial OFF state.")
    # VDD through Rp and switch shunting to the same return as the capacitor.
    off_v, on_v = (vdd / (1 + rp / resistance) for resistance in (roff, ron))
    if not on_v < low < high < off_v:
        raise ValueError("Switch equilibria cannot cross both thresholds.")
    off_tau, on_tau = (c * rp / (1 + rp / resistance) for resistance in (roff, ron))
    charge = off_tau * log1p((high - low) / (off_v - high))
    discharge = on_tau * log1p((high - low) / (low - on_v))
    first_close = off_tau * log1p((high - initial) / (off_v - high))
    period = charge + discharge
    return SelfSensingReceipt(PROFILE, sha256(raw).hexdigest(), initial, low, high,
                              off_v, on_v, off_tau, on_tau, first_close,
                              first_close + discharge, charge, discharge, period, 1 / period)


def main(argv=None):
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("profile", type=Path)
    args = parser.parse_args(argv)
    try:
        with args.profile.open("rb") as src:
            receipt = solve(src.read(MAX_BYTES + 1))
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    print(json.dumps(asdict(receipt), sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
