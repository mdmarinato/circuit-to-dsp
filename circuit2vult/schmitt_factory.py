"""Convert a bounded, grounded Schmitt RC oscillator SPICE deck to C99 DSP."""

import argparse
from dataclasses import dataclass
import hashlib
import json
import math
from pathlib import Path
import re

NUMBER = re.compile(r"([+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:e[+-]?\d+)?)(meg|[tgmkunpf])?", re.ASCII)
SCALES = {None: 1, "t": 1e12, "g": 1e9, "meg": 1e6, "k": 1e3,
          "m": 1e-3, "u": 1e-6, "n": 1e-9, "p": 1e-12, "f": 1e-15}
MAX_BYTES = 8192


def number(token):
    m = NUMBER.fullmatch(token)
    if m is None:
        raise ValueError(f"Expected a literal SPICE number, got {token!r}.")
    result = float(m[1]) * SCALES[m[2]]
    if not math.isfinite(result):
        raise ValueError("Non-finite values are not supported.")
    return result


def positive(token):
    x = number(token)
    if x <= 0:
        raise ValueError("Use strictly positive resistance, capacitance and supply values.")
    return x


@dataclass(frozen=True)
class Oscillator:
    square_node: str
    ramp_node: str
    charge_level: float
    discharge_level: float
    charge_tau: float
    discharge_tau: float
    charge_divider: float
    discharge_divider: float
    low: float
    high: float
    charge_duration: float
    discharge_duration: float
    initial_phase: float

    @property
    def frequency_hz(self):
        return 1 / (self.charge_duration + self.discharge_duration)


def compile_profile(data):
    if not 0 < len(data) <= MAX_BYTES:
        raise ValueError("Expected a SPICE circuit of at most 8 KiB.")
    text = data.decode("ascii")
    # SPICE treats the first line as a title. Ignore comments, not directives.
    rows = [line.lower().strip() for line in text.splitlines()[1:]
            if line.strip() and not line.lstrip().startswith("*")]
    if not rows or rows.pop() != ".end":
        raise ValueError("Expected one SPICE deck terminated by .end.")
    model = None
    devices = {}
    transient_seen = False
    for row in rows:
        if row.startswith(".model "):
            m = re.fullmatch(r"\.model\s+(\w+)\s+sw\s*\(([^()]+)\)", row, re.ASCII)
            if not m or model:
                raise ValueError("Expected one voltage-controlled SW model.")
            params = {}
            for token in m[2].split():
                key, sep, value = token.partition("=")
                if not sep or key in params:
                    raise ValueError("Malformed or duplicate SW parameter.")
                params[key] = number(value)
            if set(params) != {"ron", "roff", "vt", "vh"}:
                raise ValueError("SW must define exactly RON, ROFF, VT and VH.")
            model = m[1], params
        elif row.startswith(".tran "):
            fields = row.split()
            if transient_seen or len(fields) != 6 or fields[-1] != "uic":
                raise ValueError("Only one explicit .tran with UIC is supported.")
            ts, te, t0, tm = map(number, fields[1:5])
            if not (ts > 0 and tm > 0 and te > t0 == 0):
                raise ValueError("Unsupported transient analysis options.")
            transient_seen = True
        else:
            fields = row.split()
            ref = fields[0]
            if not re.fullmatch(r"[rcvs][a-z0-9_]+", ref) or ref in devices:
                raise ValueError("Unexpected directive, component or duplicate identity.")
            devices[ref] = fields[1:]

    def only(kind, expected):
        found = [v for n, v in devices.items() if n.startswith(kind)]
        if len(found) != len(expected) or sorted(map(len, found)) != sorted(expected):
            raise ValueError(f"Unexpected {kind.upper()} part count or syntax.")
        return found

    resistors = only("r", [3, 3])
    (supply, ground, voltage), = only("v", [3])
    (ramp, cap_ground, capacitance, ic), = only("c", [4])
    (square, switch_ground, rp, rn, model_id, state), = only("s", [6])
    if not transient_seen or model is None or model_id != model[0]:
        raise ValueError("Missing transient analysis or SW model.")
    if (ground != cap_ground or ground != switch_ground or ground != rn or ground != "0"
            or rp != ramp or state != "off" or not ic.startswith("ic=")
            or len({ground, supply, ramp, square}) != 4
            or not all(re.fullmatch(r"[a-z0-9_]+", node) for node in (supply, ramp, square))):
        raise ValueError("Does not match the grounded Schmitt feedback topology.")
    branches = {frozenset((a, b)): positive(v) for a, b, v in resistors}
    pullup, timing = frozenset((supply, square)), frozenset((square, ramp))
    if branches.keys() != {pullup, timing}:
        raise ValueError("Expected supply→square pull-up and square→ramp timing resistance.")
    r_pull, r_time = branches[pullup], branches[timing]
    vdd, cap = positive(voltage), positive(capacitance)
    sw = model[1]
    ron, roff, vt, vh = (sw[n] for n in ("ron", "roff", "vt", "vh"))
    low, high = vt - vh, vt + vh
    initial = number(ic[3:])
    if not (0 < ron < roff and 0 < low < high < vdd <= 100 and low <= initial < high):
        raise ValueError("Unsupported thresholds or initial condition.")
    # Bound magnitudes independently of threshold spacing to avoid arithmetic overflow.
    if not all(1e-12 <= x <= 1e14 for x in (r_pull, r_time, cap, ron, roff)):
        raise ValueError("Component magnitudes outside the supported range.")
    charge = vdd / (1 + r_pull / roff)
    discharge = vdd / (1 + r_pull / ron)
    if not discharge < low < high < charge:
        raise ValueError("Timing capacitor cannot cross both switching thresholds.")
    tc = cap * (r_time + r_pull / (1 + r_pull / roff))
    td = cap * (r_time + r_pull / (1 + r_pull / ron))
    charge_time = tc * math.log1p((high - low) / (charge - high))
    discharge_time = td * math.log1p((high - low) / (low - discharge))
    start = tc * math.log1p((initial - low) / (charge - initial))
    r_off_thevenin = r_pull / (1 + r_pull / roff)
    r_on_thevenin = r_pull / (1 + r_pull / ron)
    if not all(math.isfinite(t) and t > 0 for t in (charge_time, discharge_time, tc, td)):
        raise ValueError("Degenerate switching interval.")
    result = Oscillator(square, ramp, charge, discharge, tc, td,
                        r_off_thevenin / (r_time + r_off_thevenin),
                        r_on_thevenin / (r_time + r_on_thevenin), low, high,
                        charge_time, discharge_time, start)
    if not 20 <= result.frequency_hz <= 5000:
        raise ValueError("Oscillator frequency is outside this pilot's 20–5000 Hz range.")
    return result


def emit_c(model):
    def c(x):
        return repr(x)
    return f"""/* Generated C99: grounded Schmitt RC oscillator, electrical probe only.
 * Raw switched waveform is intentionally not bandlimited.
 * No allocations and no external input. Initialize or reset each instance.
 */
#include <math.h>

typedef struct {{ double phase, dt; }} SchmittState;

int schmitt_init(SchmittState *state, double sample_rate) {{
    if (!isfinite(sample_rate) || sample_rate < 44100.0 || sample_rate > 96000.0) return 0;
    state->phase = {c(model.initial_phase)};
    state->dt = 1.0 / sample_rate;
    return 1;
}}

void schmitt_process(SchmittState *state, double *ramp, double *square) {{
    const double phase = state->phase;
    if (phase < {c(model.charge_duration)}) {{
        const double current = ({c(model.charge_level)} - {c(model.low)}) *
                               exp(-phase / {c(model.charge_tau)});
        *ramp = {c(model.charge_level)} - current;
        *square = {c(model.charge_level)} - current * {c(model.charge_divider)};
    }} else {{
        const double current = ({c(model.high)} - {c(model.discharge_level)}) *
                               exp(-(phase - {c(model.charge_duration)}) / {c(model.discharge_tau)});
        *ramp = {c(model.discharge_level)} + current;
        *square = {c(model.discharge_level)} + current * {c(model.discharge_divider)};
    }}
    const double period = {c(model.charge_duration + model.discharge_duration)};
    state->phase = phase + state->dt;
    if (state->phase >= period) state->phase -= period;
}}
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("circuit", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        if args.output.suffix != ".c":
            raise ValueError("Expected a .c output path.")
        with args.circuit.open("rb") as handle:
            data = handle.read(MAX_BYTES + 1)
        model = compile_profile(data)
        code = emit_c(model).encode()
        with args.output.open("xb") as handle:
            handle.write(code)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps({"scope": "schmitt_rc_electrical_probe", "frequency_hz": model.frequency_hz,
                      "source_sha256": hashlib.sha256(data).hexdigest(),
                      "c_sha256": hashlib.sha256(code).hexdigest()}))


if __name__ == "__main__":
    main()
