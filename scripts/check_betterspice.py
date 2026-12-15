"""Compare the audited Korg branch in BetterSPICE and ngspice."""
import argparse
import json
import math
from pathlib import Path
import subprocess
import tempfile

from check_studio import spice_responses
from circuit2dsp.monotron_audit import audit_monotron
from spice_decks import ac_deck, korg_variants


def compare(binary):
    variants = korg_variants(audit_monotron())
    references = spice_responses(variants)
    max_gain = max_phase = 0.0
    with tempfile.TemporaryDirectory() as directory:
        for capacitance, netlist in variants.items():
            deck = Path(directory) / f"{capacitance}.cir"
            model = deck.with_suffix(".bsc")
            output = deck.with_suffix(".json")
            deck.write_text(ac_deck(netlist, f"Korg C21={capacitance}", sweep=True))
            subprocess.run([binary, "import", deck, "--no-supplies", "--out", model], check=True)
            for frequency, gain, phase in references[capacitance]:
                warped = 48_000 / math.pi * math.tan(math.pi * frequency / 48_000)
                subprocess.run([binary, "ac", model, "--source", "VIN",
                                "--fstart", str(warped), "--fstop", str(warped * 1.01),
                                "--out", output], check=True, capture_output=True)
                result = json.loads(output.read_text())
                if result["diags"] or not math.isclose(result["f"][0], warped, rel_tol=1e-9):
                    raise ValueError(f"Unexpected BetterSPICE result at {warped:g} Hz.")
                signal, = [row for row in result["series"] if row["name"].lower() == "v(out)"]
                actual_gain, actual_phase = signal["mag_db"][0], signal["phase_deg"][0]
                max_gain = max(max_gain, abs(actual_gain - gain))
                max_phase = max(max_phase, abs((actual_phase - phase + 180) % 360 - 180))
                print(f"{capacitance:>5} {warped:10.4f} Hz  {actual_gain:.9f} dB  {actual_phase:.9f} deg")
    print(f"Maximum error vs ngspice: {max_gain:.3g} dB, {max_phase:.3g} deg")
    if not (max_gain < 0.01 and max_phase < 0.1):
        raise SystemExit("The AC responses exceed the comparison tolerances.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bspice", default="bspice", help="Path to the BetterSPICE CLI.")
    compare(parser.parse_args().bspice)
