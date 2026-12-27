"""Offline C99 candidate for numeric samples of an already inspected ideal RC circuit."""

from argparse import ArgumentParser
from math import isfinite
from pathlib import Path

from .native_self_sensing_sw import MAX_BYTES, inspect

RATES = (44100, 48000, 96000)


def emit_c(raw: bytes, sample_rate: int) -> str:
    """Reinspect exact native bytes; never accept a caller-supplied report as evidence."""
    if type(sample_rate) is not int or sample_rate not in RATES:
        raise ValueError("Choose the exact integer sample rate 44100, 48000, or 96000.")
    report = inspect(raw)
    timing = report["ideal_analytical_timing"]
    # These are numerical engineering bounds, not anti-aliasing or a promise
    # that a narrow dwell will appear in the sampled switching-state trace.
    if (not all(isfinite(x) for x in timing.values() if isinstance(x, float))
            or timing["frequency_hz"] > sample_rate / 8
            or max(timing["first_close_s"], timing["period_s"]) > 60
            or min(timing["charge_s"], timing["discharge_s"]) < .001 / sample_rate):
        raise ValueError("Circuit timing is outside the bounded raw numerical sampling profile.")
    def c(key):
        return repr(timing[key])

    return f"""/* Numeric ideal RC probe; no audio, anti-aliasing or physical-switch model.
 * Exact inspected native source SHA-256: {report['source_sha256']}
 * Fixed sample rate: {sample_rate}; output is voltage at t=n/rate, starting at t=0.
 * At a representable exact event, the post-transition switch state is exposed.
 */
#include <math.h>
#include <stddef.h>

typedef struct {{
    double time;    /* startup elapsed or steady-cycle phase */
    double correction; /* time minus this rounding correction is the represented phase */
    int steady;
}} c2d_sw_state;

void c2d_sw_reset(c2d_sw_state *s) {{
    s->time = 0.0;
    s->correction = 0.0;
    s->steady = 0;
}}

/* Compensate repeated sub-ulp additions at long phases. Do not build
 * with floating-point reassociation (-ffast-math). */
static void advance(c2d_sw_state *s, double dt) {{
    const double step = dt - s->correction;
    const double sum = s->time + step;
    s->correction = (sum - s->time) - step;
    s->time = sum;
}}

static double rc_probe(double start, double goal, double time, double tau) {{
    return start + (goal - start) * (-expm1(-time / tau));
}}

void c2d_sw_process(c2d_sw_state *s, double *voltage, unsigned char *closed, size_t n) {{
    const double dt = 1.0 / {sample_rate}.0;
    const double first_close = {c('first_close_s')};
    const double period = {c('period_s')};
    const double discharge = {c('discharge_s')};
    const double upper = {c('upper_v')}, lower = {c('lower_v')};
    const double supply_eq = {c('off_equilibrium_v')}, shunt_eq = {c('on_equilibrium_v')};
    const double charge_tau = {c('off_tau_s')}, discharge_tau = {c('on_tau_s')};
    const double initial = {c('initial_v')};
    /* The enforced period >= eight samples ensures at most one wrap per
       step. The analytic phase also accounts for both thresholds when both
       fall between adjacent samples; no event loop or skipped dead time. */
    for (size_t i = 0; i < n; ++i) {{
        if (!s->steady) {{
            voltage[i] = rc_probe(initial, supply_eq, s->time - s->correction, charge_tau);
            closed[i] = 0;
            advance(s, dt);
            if (s->time - first_close >= s->correction) {{
                /* Nearby binary64 subtraction is exact; carry correction. */
                s->time -= first_close;
                s->steady = 1;
            }}
        }} else {{
            const double since_reopen = (s->time - discharge) - s->correction;
            if (since_reopen < 0.0) {{
                voltage[i] = rc_probe(upper, shunt_eq, s->time - s->correction, discharge_tau);
                closed[i] = 1;
            }} else {{
                voltage[i] = rc_probe(lower, supply_eq, since_reopen, charge_tau);
                closed[i] = 0;
            }}
            advance(s, dt);
            if (s->time - period >= s->correction) s->time -= period;
        }}
    }}
}}
"""


def main(argv=None):
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("native_spice", type=Path)
    parser.add_argument("--sample-rate", required=True, type=int, choices=RATES)
    args = parser.parse_args(argv)
    try:
        with args.native_spice.open("rb") as src:
            output = emit_c(src.read(MAX_BYTES + 1), args.sample_rate)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(output, end="")


if __name__ == "__main__":
    main()
