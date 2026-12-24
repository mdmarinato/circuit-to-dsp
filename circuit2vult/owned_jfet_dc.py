"""Export C99 for the exact owned, static nJFET bench; no native import."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

DECLARATION = {
    "profile": "owned-jfet-dc-1",
    "pins": {"D": "out", "G": "gate", "S": "return"},
    "source": {"between": ["in", "return"], "input_v": [-0.08, 0.08]},
    "gate": {"between": ["gate", "return"], "bias_v": [-1.6, -0.8, -0.4]},
    "series": {"between": ["in", "out"], "ohm": 1000},
    "load": {"between": ["out", "return"], "ohm": 10000},
    "model": {"type": "authored_njf_level_1_triode", "vto_v": -2,
              "beta_a_per_v2": 0.00045, "lambda_per_v": 0.025,
              "temperature_c": 27, "intrinsic_capacitance_f": 0,
              "intrinsic_drain_ohm": 0, "intrinsic_source_ohm": 0},
}


def unique(pairs):
    result = {}
    for name, value in pairs:
        if name in result:
            raise ValueError(f"Duplicate declaration key: {name}")
        result[name] = value
    return result


def generate(raw):
    if len(raw) > 8192:
        raise ValueError("Declaration exceeds 8 KiB.")
    declared = json.loads(raw, object_pairs_hook=unique)
    if json.dumps(declared, sort_keys=True) != json.dumps(DECLARATION, sort_keys=True):
        raise ValueError("Only the exact owned pins, wiring, model and bias window are qualified.")
    return f"""/* Owned static nJFET numeric probe; declaration SHA-256 {sha256(raw).hexdigest()}. */
#include <errno.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>

static int parse(const char *token, double *value) {{
    char *end;
    errno = 0;
    *value = strtod(token, &end);
    return errno == 0 && token != end && *end == '\\0' && isfinite(*value);
}}

static double kcl(double input, double out, double gate) {{
    double lower = out < 0.0 ? out : 0.0;
    double vds = fabs(out);
    double overdrive = gate - lower - ({DECLARATION["model"]["vto_v"]}.0);
    double channel = {DECLARATION["model"]["beta_a_per_v2"]} * (2.0 * overdrive - vds) * vds *
                     (1.0 + {DECLARATION["model"]["lambda_per_v"]} * vds);
    return (input - out) / {DECLARATION["series"]["ohm"]}.0 -
           out / {DECLARATION["load"]["ohm"]}.0 - copysign(channel, out);
}}

int main(int argc, char **argv) {{
    double input, gate, lo, hi;
    int i;
    if (argc != 3 || !parse(argv[1], &input) || !parse(argv[2], &gate) ||
        input < -0.08 || input > 0.08 ||
        (gate != -1.6 && gate != -0.8 && gate != -0.4)) {{
        fputs("Use an input from -0.08 to +0.08 V and a gate of -1.6, -0.8 or -0.4 V.\\n", stderr);
        return 2;
    }}
    lo = input < 0.0 ? input : 0.0;
    hi = input > 0.0 ? input : 0.0;
    for (i = 0; i < 52; ++i) {{
        double mid = (lo + hi) / 2.0;
        if (kcl(input, mid, gate) > 0.0) lo = mid;
        else hi = mid;
    }}
    printf("%.17g\\n", (lo + hi) / 2.0);
    return ferror(stdout) ? 1 : 0;
}}
"""


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("declaration", type=Path)
    cli.add_argument("--out", type=Path, required=True, help="new file for generated C99")
    args = cli.parse_args()
    try:
        with args.declaration.open("rb") as source:
            code = generate(source.read(8193))
        with args.out.open("x", encoding="ascii") as output:
            output.write(code)
    except (OSError, ValueError, RecursionError) as exc:
        cli.exit(2, f"Export refused: {exc}\n")


if __name__ == "__main__":
    main()
