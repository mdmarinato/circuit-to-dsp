"""Check the documented Compressor V2 bias-divider fragment, not the OTA or full pedal."""

from hashlib import sha256
import json
from math import isfinite
from pathlib import Path
from tempfile import TemporaryDirectory

from circuit2dsp.spice_runtime import load_spice

SUPPLY = 8.95
UPPER = 56_000
LOWER = 27_000
BASE = 1.9
# Series path to the Q1 base with coupling and bypass capacitors open at DC.
VARIANTS = {"ross": (940_000, 2.90, 0.05), "dyna": (1_000_000, 2.76, 0.005)}
DECK = """Authored Compressor V2 DC divider fragment, fixed measured base
Vcc rail 0 {supply}
Vbase base 0 {base}
Rtop rail bias {upper}
Rbottom bias 0 {lower}
Rload bias base {load}
.end
"""


def node(upper, lower, load):
    return (SUPPLY / upper + BASE / load) / (1 / upper + 1 / lower + 1 / load)


def native(upper, lower, load):
    spice = load_spice()
    if spice.ngSpice_Init(*([None] * 7)):
        raise RuntimeError("Could not initialize ngspice.")

    def cmd(command):
        if spice.ngSpice_Command(command.encode()):
            raise RuntimeError(f"Native command failed: {command}")

    with TemporaryDirectory(prefix="c2d-comp-v2-bias-") as tmp:
        source, result = (Path(tmp) / n for n in ("bias.cir", "bias.tsv"))
        source.write_text(DECK.format(supply=SUPPLY, base=BASE, upper=upper,
                                      lower=lower, load=load))
        try:
            cmd(f"source {source}")
            cmd("set wr_singlescale")
            cmd("set numdgt=16")
            cmd("op")
            cmd(f"wrdata {result} v(bias)")
            value = float(result.read_text().split()[-1])
            if not isfinite(value):
                raise ValueError("Native DC output was not finite.")
            return value, sha256(source.read_bytes()).hexdigest()
        finally:
            cmd("destroy all")


def variant(load, measured, rounding):
    nominal = node(UPPER, LOWER, load)
    result, digest = native(UPPER, LOWER, load)
    swapped, _ = native(LOWER, UPPER, load)
    current_gap = (SUPPLY - measured) / UPPER - measured / LOWER - (measured - BASE) / load
    return {
        "nominal_analytic_v": nominal, "nominal_ngspice_v": result,
        "published_v": measured, "printed_rounding_half_width_v": rounding,
        "nominal_within_printed_rounding": abs(measured - nominal) <= rounding,
        "additional_sink_for_exact_published_dc_a": current_gap,
        "solver_delta_v": abs(result - nominal), "swapped_divider_delta_v": abs(swapped - result),
        "bench_sha256": digest,
    }


def run():
    rows = {name: variant(*settings) for name, settings in VARIANTS.items()}
    # This validates the fragment and catches merging two distinct reference columns.
    passed = (all(r["solver_delta_v"] < 1e-9 and r["swapped_divider_delta_v"] > 1
                  for r in rows.values())
              and rows["ross"]["nominal_within_printed_rounding"]
              and not rows["dyna"]["nominal_within_printed_rounding"])
    return {"scope": "DC divider with fixed observed base; not an OTA/model or conversion",
            "supply_v": SUPPLY, "fixed_input_transistor_base_v": BASE, "variants": rows,
            "passed": passed}


if __name__ == "__main__":
    report = run()
    print(json.dumps(report, indent=2, allow_nan=False))
    raise SystemExit(0 if report["passed"] else 1)
