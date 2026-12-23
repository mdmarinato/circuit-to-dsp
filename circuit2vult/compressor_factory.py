"""Recognize a bounded SPICE envelope compressor and emit causal C99 DSP."""

import argparse
from dataclasses import dataclass
import hashlib
import json
import math
from pathlib import Path
import re

from .schmitt_factory import MAX_BYTES, number, positive

NODE = r"[a-z0-9_]+"
VALUE = r"[a-z0-9.+-]+"
RECTIFIER = rf"v=abs\(v\(({NODE})\)\)"
CURRENT = rf"i=max\(v\(({NODE})\)-v\(({NODE})\),0\)/({VALUE})"
GAIN = rf"v=exp\(-({VALUE})\*ln\(max\(1,v\(({NODE})\)/({VALUE})\)\)\)"
OUTPUT = rf"v=v\(({NODE})\)\*v\(({NODE})\)"
COMPRESSOR_STATE_DECLARATION = "typedef struct { double env, a, r; } CompressorState;"


@dataclass(frozen=True)
class Compressor:
    attack_seconds: float
    release_seconds: float
    threshold_volts: float
    reduction_exponent: float

    @property
    def ratio(self):
        return 1 / (1 - self.reduction_exponent)


def compile_compressor(data: bytes) -> Compressor:
    if not 0 < len(data) <= MAX_BYTES:
        raise ValueError("Expected a circuit of at most 8 KiB.")
    lines = [row.lower().strip() for row in data.decode("ascii").splitlines()[1:]
             if row.strip() and not row.lstrip().startswith("*")]
    if len(lines) != 7 or lines.pop() != ".end":
        raise ValueError("Expected six supported components followed by .end.")

    components = {}
    for line in lines:
        m = re.fullmatch(rf"([bc][a-z0-9_]+)\s+({NODE})\s+({NODE})\s+([^\s]+)",
                         line, re.ASCII)
        if not m or m[1] in components:
            raise ValueError("Unknown directive or duplicate/malformed component.")
        components[m[1]] = m[2], m[3], m[4]

    capacitors = [entry for ref, entry in components.items() if ref.startswith("c")]
    if len(capacitors) != 1:
        raise ValueError("Expected a single detector capacitor.")
    (env, cap_ground, cap_text), = capacitors
    if cap_ground != "0":
        raise ValueError("The detector capacitor must reference ground.")
    capacitance = positive(cap_text)
    sources = [entry for ref, entry in components.items() if ref.startswith("b")]

    def matching(rule):
        def matches():
            for pos, neg, body in sources:
                m = re.fullmatch(rule, body)
                if m:
                    yield pos, neg, *m.groups()
        return list(matches())

    rectifiers, currents, gains, outputs = map(matching, (RECTIFIER, CURRENT, GAIN, OUTPUT))
    if (len(rectifiers), len(currents), len(gains), len(outputs)) != (1, 2, 1, 1):
        raise ValueError("Expected one rectifier, two detector currents, one gain law and one output.")
    (rect, rect_ground, source), = rectifiers
    (gain, gain_ground, exponent, detector, threshold), = gains
    (out, out_ground, signal, gain_signal), = outputs
    if (not rect_ground == gain_ground == out_ground == "0" or detector != env
            or signal != source or gain_signal != gain
            or len({"0", env, rect, source, gain, out}) != 6):
        raise ValueError("Behavioral sources do not form the supported feed-forward topology.")
    current_paths = {(p, n, a, b): v for p, n, a, b, v in currents}
    charging = "0", env, rect, env
    discharging = env, "0", env, rect
    if current_paths.keys() != {charging, discharging}:
        raise ValueError("Charge/discharge current directions or detector connections are unsupported.")

    attack = positive(current_paths[charging]) * capacitance
    release = positive(current_paths[discharging]) * capacitance
    knee = positive(threshold)
    slope = number(exponent)
    if not (.0002 <= attack <= release <= 2 and .001 <= knee <= 10 and .05 <= slope <= .95):
        raise ValueError("Detector, threshold or ratio is outside the supported range.")
    return Compressor(attack, release, knee, slope)


def emit_compressor_c(model: Compressor):
    return f"""/* Generated feed-forward compressor; mono voltage-domain input and output.
 * No lookahead or makeup; no allocation in the processing path.
 * Call init once per instance/rate. Reset clears the previous envelope.
 * Each sample uses the accumulated envelope at n/fs, then advances state.
 */
#include <math.h>

{COMPRESSOR_STATE_DECLARATION}

int compressor_init(CompressorState *s, double sample_rate) {{
    if (!isfinite(sample_rate) || sample_rate < 44100.0 || sample_rate > 96000.0) return 0;
    s->env = 0.0;
    s->a = -expm1(-1.0 / (sample_rate * {model.attack_seconds!r}));
    s->r = -expm1(-1.0 / (sample_rate * {model.release_seconds!r}));
    return 1;
}}

void compressor_reset(CompressorState *s) {{ s->env = 0.0; }}
double compressor_detector(const CompressorState *s) {{ return s->env; }}

double compressor_next(CompressorState *s, double x) {{
    if (!isfinite(x)) x = 0.0;
    const double env = s->env;
    const double magnitude = fabs(x);
    const double gain = env <= {model.threshold_volts!r} ? 1.0 :
        pow(env / {model.threshold_volts!r}, -{model.reduction_exponent!r});
    const double coefficient = magnitude > env ? s->a : s->r;
    s->env += coefficient * (magnitude - env);
    return x * gain;
}}
"""


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("input", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    try:
        if args.output.suffix != ".c":
            raise ValueError("Expected a .c output path.")
        with args.input.open("rb") as handle:
            data = handle.read(MAX_BYTES + 1)
        model = compile_compressor(data)
        code = emit_compressor_c(model).encode("ascii")
        with args.output.open("xb") as handle:
            handle.write(code)
    except (ValueError, OSError) as exc:
        cli.error(str(exc))
    print(json.dumps({
        "attack_ms": 1000 * model.attack_seconds, "release_ms": 1000 * model.release_seconds,
        "ratio": model.ratio, "threshold_volts": model.threshold_volts,
        "source_sha256": hashlib.sha256(data).hexdigest(), "c_sha256": hashlib.sha256(code).hexdigest(),
        "scope": "generic_feed_forward_compressor",
    }))
