"""Emit a causal C99 numerical probe for the strict one-node voltage lab."""

from argparse import ArgumentParser
from math import exp, expm1
from pathlib import Path

from .native_self_sensing_sw import MAX_BYTES, inspect
from .native_self_sensing_sw_band import fir
from .native_self_sensing_sw_c99 import RATES


def emit_stream_c(raw, rate):
    """Retain the original exact-per-aperture implementation."""
    return _emit_stream_c(raw, rate, False)


def emit_stream_recurrence_c(raw, rate):
    """Emit an independent, bounded interior-recurrence variant for comparison only."""
    return _emit_stream_c(raw, rate, True)


def _emit_stream_c(raw, rate, recurrence):
    if type(rate) is not int or rate not in RATES:
        raise ValueError("Choose 44100, 48000, or 96000 Hz.")
    report = inspect(raw)
    q = report["ideal_analytical_timing"]
    if (q["period_s"] < 8 / rate or max(q["period_s"], q["first_close_s"]) > 60
            or min(q["discharge_s"], q["charge_s"]) < .001 / rate):
        raise ValueError("Timing outside the bounded numerical streaming profile.")
    taps = fir()[:257]
    tap_source = ",\n".join("    " + ", ".join(repr(float(x)) for x in taps[i:i+4])
                            for i in range(0, 257, 4))
    variant_fields = variant_constants = variant_reset = variant_suffix = ""
    variant_partial = variant_switch = variant_fast_path = ""
    if recurrence:
        dt = 1 / (8 * rate)
        taus = [q["off_tau_s"], q["on_tau_s"], q["off_tau_s"]]
        decay = ", ".join(repr(exp(-dt / t)) for t in taus)
        weight = ", ".join(repr(-t * expm1(-dt / t)) for t in taus)
        variant_suffix = " (bounded interior recurrence)"
        variant_fields = "    double interior_offset_v;\n    unsigned interiors;\n"
        variant_constants = (f"static const double full_decay[] = {{ {decay} }};\n"
                             f"static const double full_weight[] = {{ {weight} }};\n")
        variant_reset = "    s->interior_offset_v = baseline[0] - equilibrium[0];\n    s->interiors = 0;\n"
        variant_partial = """            s->interior_offset_v = (baseline[phase] - equilibrium[phase]) *
                exp(-(s->elapsed - s->correction) / tau[phase]);
            s->interiors = 0;
"""
        variant_switch = """        s->interior_offset_v = baseline[s->phase] - equilibrium[s->phase];
        s->interiors = 0;
"""
        variant_fast_path = """    const unsigned interior = s->phase;
    if (dt == aperture && dt < (duration[interior] - s->elapsed) + s->correction) {
        if (s->interiors == 256) {
            s->interior_offset_v = (baseline[interior] - equilibrium[interior]) *
                exp(-(s->elapsed - s->correction) / tau[interior]);
            s->interiors = 0;
        }
        const double area = equilibrium[interior] * aperture +
            s->interior_offset_v * full_weight[interior];
        s->interior_offset_v *= full_decay[interior];
        ++s->interiors;
        advance(s, dt);
        return area;
    }
"""
    return f"""/* C99 causal numeric capacitor-voltage probe, {rate} Hz, no audio{variant_suffix}.
 * Input SHA-256: {report['source_sha256']}
 * Output n represents aperture-centered time (n-32)/rate.
 * Output n is available after input aperture end (n+1/16)/rate.
 * Caller owns state. Reset establishes IC-held prehistory and physical t=0.
 */
#include <math.h>
#include <stddef.h>

enum {{ C2D_TAPS = 513, C2D_HALF = 256 }};
typedef struct {{
    double history[2 * C2D_TAPS];
    double elapsed;
    double correction;
    unsigned head;
    unsigned phase;
    unsigned started;
{variant_fields}}} c2d_sw_stream_state;

static const double coefficients[257] = {{
{tap_source}
}};
static const double duration[] = {{ {q['first_close_s']!r}, {q['discharge_s']!r}, {q['charge_s']!r} }};
static const double baseline[] = {{ {q['initial_v']!r}, {q['upper_v']!r}, {q['lower_v']!r} }};
static const double equilibrium[] = {{ {q['off_equilibrium_v']!r}, {q['on_equilibrium_v']!r}, {q['off_equilibrium_v']!r} }};
static const double tau[] = {{ {q['off_tau_s']!r}, {q['on_tau_s']!r}, {q['off_tau_s']!r} }};
static const double aperture = 1.0 / ({rate}.0 * 8.0);
{variant_constants}
size_t c2d_sw_stream_state_bytes(void) {{
    return sizeof(c2d_sw_stream_state);
}}

void c2d_sw_stream_reset(c2d_sw_stream_state *s) {{
    for (unsigned i = 0; i < 2 * C2D_TAPS; ++i) s->history[i] = baseline[0];
    s->elapsed = 0.0;
    s->correction = 0.0;
    s->head = 0;
    s->phase = 0;
    s->started = 0;
{variant_reset}}}

/* Long phases must not accrue a systematic elapsed error per aperture.
 * Do not compile with floating-point reassociation (-ffast-math). */
static void advance(c2d_sw_stream_state *s, double dt) {{
    const double step = dt - s->correction;
    const double sum = s->elapsed + step;
    s->correction = (sum - s->elapsed) - step;
    s->elapsed = sum;
}}

static double segment_area(unsigned phase, double offset, double dt) {{
    const double diff = baseline[phase] - equilibrium[phase];
    return equilibrium[phase] * dt -
        diff * exp(-offset / tau[phase]) * tau[phase] * expm1(-dt / tau[phase]);
}}

static double aperture_integral(c2d_sw_stream_state *s, double dt) {{
{variant_fast_path}    double result = 0.0;
    /* The validated period is >=64 apertures. This bounds each aperture
       to at most two boundaries and thus at most three pieces. */
    for (unsigned piece = 0; piece < 3 && dt > 0.0; ++piece) {{
        const unsigned phase = s->phase;
        const double left = (duration[phase] - s->elapsed) + s->correction;
        if (dt < left) {{
            result += segment_area(phase, s->elapsed - s->correction, dt);
            advance(s, dt);
{variant_partial}            break;
        }}
        result += segment_area(phase, s->elapsed - s->correction, left);
        dt -= left;
        s->elapsed = 0.0;
        s->correction = 0.0;
        s->phase = phase == 1 ? 2 : 1;
{variant_switch}    }}
    return result;
}}

static void push(c2d_sw_stream_state *s, double value) {{
    s->history[s->head] = s->history[s->head + C2D_TAPS] = value;
    if (++s->head == C2D_TAPS) s->head = 0;
}}

void c2d_sw_stream_process(c2d_sw_stream_state *s, double *volts, size_t frames) {{
    for (size_t frame = 0; frame < frames; ++frame) {{
        if (!s->started) {{
            /* k=0 window crosses t=0, with exactly half in IC prehistory. */
            push(s, baseline[0] * .5 + aperture_integral(s, aperture * .5) / aperture);
            s->started = 1;
        }} else {{
            for (unsigned k = 0; k < 8; ++k)
                push(s, aperture_integral(s, aperture) / aperture);
        }}
        const double *newest = &s->history[s->head + C2D_TAPS - 1];
        double y = coefficients[C2D_HALF] * newest[-C2D_HALF];
        for (int i = 0; i < C2D_HALF; ++i)
            y += coefficients[i] * (newest[-i] + newest[i - (C2D_TAPS - 1)]);
        volts[frame] = y;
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
            code = emit_stream_c(src.read(MAX_BYTES + 1), args.sample_rate)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(code, end="")


if __name__ == "__main__":
    main()
