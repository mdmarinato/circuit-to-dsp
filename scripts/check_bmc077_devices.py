"""Review candidate devices against the visible DAC. Run with local TI PDFs only."""
import argparse
import json

from hashlib import sha256
from pathlib import Path
import subprocess

from scripts.check_bmc077_visible_roles import AMP, BUF

BUFFER = "0d1ae0a435e619f3f6272b4464b1288346ca4a5b6b81d8ecd6d4794651b81016"
PAIRS = ((3, 2), (5, 4), (7, 6), (9, 10), (11, 12), (14, 15))


def review(pdf, digest, phrases):
    if pdf.is_symlink() or not pdf.is_file() or sha256(pdf.read_bytes()).hexdigest() != digest:
        raise ValueError(f"Unverified candidate {pdf.name}")
    text = subprocess.check_output(["pdftotext", "-layout", pdf, "-"], text=True)
    flat = " ".join(text.split())
    for phrase in phrases:
        if phrase not in flat:
            raise ValueError(f"Missing data sheet condition {phrase}")


def buffer_pins(roles=BUF):
    expected = {1: "v5", 8: "gnd"}
    for bit, (source, output) in enumerate(PAIRS, 1):
        expected[source] = f"bit{bit}_in"
        expected[output] = f"bit{bit}_out"
    if roles != expected:
        raise ValueError("Buffer ports differ from the six ordered channels")
    return {"orderable": "CD4050BE", "revision": "SCHS046L", "sha256": BUFFER,
            "pins_1_to_16": [expected.get(i, "candidate_NC_source_absent") for i in range(1, 17)],
            "page_4_inverting_wording_conflicts_with_table_7_2": True,
            "table_7_2_output_for_low_high": [0, 1], "fitted_part_verified": False}


def review_buffer(directory):
    review(directory / "cd4050b.pdf", BUFFER, (
        "SCHS046L", "CD4050BE Active Production PDIP (N) | 16",
        "Pin Functions: CD4050B", "NC 13, 16", "G 2 O Inverting output 1. G = A",
        "CD4050B device is a noninverting hex buffer",
        "Table 7-2. Function Table for CD4050B INPUT OUTPUT A, B, C, D, E, F G, H, I, J, K, L H H L L"))
    return buffer_pins()


def classify(vin, supply):
    """Only the 5 V column, within the imposed input span, at the pins."""
    if supply != 5 or not 0 <= vin <= 5:
        return None
    if vin <= 1.5:
        return 0
    if vin >= 3.5:
        return 1
    return None


def buffer_limits(directory):
    review(directory / "cd4050b.pdf", BUFFER, (
        "VCC 3 18 V", "VOUT = 0.5V, VCC = 5V, Full temperature range 1.5",
        "VOUT = 4.5V, VCC = 5V TA = 25°C 3.5",
        "VOUT = 0.4V, VIN = 0 or 5V, VCC = 5V TA = 25°C 3.2 6.4",
        "VOUT = 4.6V, VIN = 0 or 5V, VCC = 5V TA = 25°C –0.65 –1.2",
        "TA = 25°C, Input tr and tf = 20ns, CL = 50pF, RL = 200kΩ",
        "VIN = 5V, VCC = 5V 70 140", "VIN = 5V, VCC = 5V 55 110"))
    return {"recommended_supply_v": [3, 18], "vcc_v": 5, "vil_max_v": 1.5, "vih_min_v": 3.5,
            "min_drive_magnitude_mA_at_25C_rail_inputs": {"sink_at_0.4V": 3.2, "source_at_4.6V": .65},
            "max_delay_ns_25C_20ns_edges_50pF_200k": {"LH": 140, "HL": 110},
            "output_impedance_known": False}


AMPLIFIER = "e884f5ddb351d5652c811182d05e696dc57f101c3c7a40b63f23d072e3b9136a"


def amp_pins(roles=AMP):
    expected = ["amp_out", "minus_feedback", "ladder1", "vn",
                "gnd", "gnd", "visible_unwired_stub", "vp"]
    if roles != dict(enumerate(expected, 1)):
        raise ValueError("TL072 drawing differs")
    return {"orderable": "TL072CP", "revision": "SLOS080W", "sha256": AMPLIFIER,
            "functions": ["1OUT", "1IN-", "1IN+", "VCC-", "2IN+", "2IN-", "2OUT", "VCC+"],
            "drawing": expected, "feedback_ground_prose_pin": 7, "drawing_pin": 2,
            "supply_span_v": [4.5, 40], "recommended_input_at_ideal_pm12_v": [-8, 12.1],
            "pm15_only": {"common_mode_min_span_v": [-11, 11],
                          "min_peak_v_full_range_at_2k": 10, "min_peak_v_full_range_at_10k": 12},
            "pm12_swing_verified": False, "unused_section_stable": None}


def review_amp(directory):
    review(directory / "tl072.pdf", AMPLIFIER, (
        "SLOS080W", "TL072CP Active Production PDIP (P) | 8", "Table 4-3. Pin Functions: TL072x",
        "1IN– 2 Input Inverting input", "2OUT 7 Output Output",
        "All other devices 4.5 40", "All other devices (VCC–) + 4 (VCC+) + 0.1",
        "5.8 Electrical Characteristics (DC) for TL07xC", "VCM ±11", "RL ≥ 2 kΩ ±10",
        "RL ≥ 10 kΩ ±12"))
    return amp_pins()


def regulator(visible):
    from scripts.check_bmc072_regulator_candidate import SHA
    if visible["regulator_visible_roles"] != {"1": "v5", "2": "gnd", "3": "vp"}:
        raise ValueError("Regulator contacts differ")
    shunts = [c for _, c, a, b in visible["capacitors"] if {a, b} == {"v5", "gnd"}]
    if shunts != [1e-8]:
        raise ValueError("Expected only the drawn buffer bypass")
    return {"orderable": "LM78L05ACZ/NOPB", "sha256": SHA, "pin_functions": ["OUT", "GND", "IN"],
            "drawn_5v_bypass_f": sum(shunts), "recommended_load_cap_min_f": 1e-7,
            "meets_recommendation": sum(shunts) >= 1e-7,
            "load_in_1_to_40_mA_verified": False, "regulation_verified": False}


def measure(directory):
    from scripts.check_bmc072_regulator_candidate import measure as check_regulator
    from scripts.check_bmc077_visible_roles import measure as visible
    check_regulator(directory / "lm78l.pdf")
    return {"buffer": review_buffer(directory), "limits": buffer_limits(directory),
            "amplifier": review_amp(directory), "regulator": regulator(visible()),
            "whole_circuit_DSP_qualified": False, "physical_qualified": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    print(json.dumps(measure(parser.parse_args().directory), indent=2, allow_nan=False))
