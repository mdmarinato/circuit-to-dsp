"""Offline-only proof for an explicitly ideal one-output RC oscillator."""

from dataclasses import dataclass
from hashlib import sha256
from math import isfinite, log1p
import re

PROFILE = "c2d.ideal_bipolar_rc.v1"
RATES = {44100, 48000, 96000}
NUMBER = re.compile(r"[0-9]{1,10}(?:\.[0-9]{1,10})?(?:e[+-]?[0-9]{1,2})?")
# This deliberately describes one topology, not a SPICE or CircuitJS dialect.
RECORDS = {
    "port": ("output", "OUT", "0", "unloaded"),
    "amp": ("ideal_comparator", "POS", "TIMING", "OUT", "0"),
    "r_timing": ("OUT", "TIMING"),
    "c_timing": ("TIMING", "0"),
    "r_feedback": ("OUT", "POS"),
    "r_ground": ("POS", "0"),
}


@dataclass(frozen=True)
class IdealBipolar:
    source_sha256: str
    rail_v: float
    trip_v: float
    half_period_s: float

    @property
    def frequency_hz(self):
        return .5 / self.half_period_s


def _number(token, lo, hi):
    if not NUMBER.fullmatch(token):
        raise ValueError("Use unsigned decimal SI values in the ideal bipolar profile.")
    value = float(token)
    if not isfinite(value) or not lo <= value <= hi:
        raise ValueError("The ideal bipolar parameter is outside the qualified range.")
    return value


def read_ideal_bipolar(raw: bytes) -> IdealBipolar:
    """Check all topology and boundary declarations before deriving a period."""
    if not 0 < len(raw) <= 1024 or not raw.isascii():
        raise ValueError("Expected a small ASCII ideal bipolar circuit.")
    if any(not 32 <= byte <= 126 and byte not in (9, 10, 13) for byte in raw):
        raise ValueError("Unexpected control byte in ideal bipolar circuit.")
    rows = [line.split() for line in raw.decode("ascii").splitlines() if line.strip()]
    if not rows or rows[0] != [PROFILE] or len(rows) != 1 + len(RECORDS):
        raise ValueError("Expected the exact explicit ideal bipolar profile and six records.")
    fields = {}
    for name, *args in rows[1:]:
        contacts = RECORDS.get(name)
        if (contacts is None or name in fields or tuple(args[:len(contacts)]) != contacts
                or len(args) != len(contacts) + (name != "port")):
            raise ValueError("Unexpected or conflicting ideal bipolar topology or port.")
        fields[name] = args[-1]
    rail_v = _number(fields["amp"], 1, 24)
    rt = _number(fields["r_timing"], 1e3, 1e7)
    ct = _number(fields["c_timing"], 1e-9, 1e-5)
    rf = _number(fields["r_feedback"], 1e3, 1e7)
    rg = _number(fields["r_ground"], 1e3, 1e7)
    beta = rg / (rf + rg)
    if not .1 <= beta <= .9:
        raise ValueError("The feedback threshold is outside the qualified range.")
    half_period = rt * ct * log1p(2 * beta / (1 - beta))
    result = IdealBipolar(sha256(raw).hexdigest(), rail_v, rail_v * beta, half_period)
    if not 15 <= result.frequency_hz <= 2400:
        raise ValueError("The ideal oscillator frequency is outside 15 to 2400 Hz.")
    return result


def emit_ideal_bipolar_c(raw: bytes, *, sample_rate: int = 48000) -> str:
    """Emit numerical steady-state rail sampling; writes no files and renders no audio."""
    model = read_ideal_bipolar(raw)
    if type(sample_rate) is not int or sample_rate not in RATES:
        raise ValueError("Choose 44100, 48000 or 96000 Hz.")
    step = model.frequency_hz / sample_rate
    return f"""/* Explicitly ideal bipolar RC, steady state only; OUT relative to 0.
 * No physical comparator or startup model. Source SHA-256: {model.source_sha256}
 * State is bounded and must be initialized before use. No antialiasing.
 */
typedef struct {{ double phase; }} C2DIdealBipolar;

void c2d_ideal_bipolar_reset(C2DIdealBipolar *state)
{{
    state->phase = 0.0;
}}

double c2d_ideal_bipolar_next(C2DIdealBipolar *state)
{{
    const double output = state->phase < 0.5 ? {model.rail_v:.16e} : -{model.rail_v:.16e};
    state->phase += {step:.17g};
    if (state->phase >= 1.0) state->phase -= 1.0;
    return output;
}}
"""
