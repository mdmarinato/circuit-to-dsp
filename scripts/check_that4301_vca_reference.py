"""Measure the pinned THAT4301 VCA current gain with a signed DC probe."""
import argparse
import ctypes as c
from hashlib import sha256
import json
import math
from pathlib import Path

from circuit2dsp.spice_runtime import load_spice
from scripts.check_factory_compressor import Vec
from scripts.check_that4301_rms_reference import ARCHIVE_SHA256, MODEL_SHA256, pinned_model

BOLTZMANN_EV = 8.617333262e-5
CONTROL_CASES = {
    "unity": (0., 0.),
    "boost": (.065, 0.),
    "cut": (0., .065),
    "common_mode": (.065, .065),
    "split_boost": (.0325, -.0325),
    "negative_plus_cut": (-.065, 0.),
    "negative_minus_boost": (0., -.065),
    "wide_boost": (.130, 0.),
    "wide_cut": (0., .130),
}


def analytic_gain_db(plus_v, minus_v, temperature_c):
    """Two-junction thermal model, independent of the vendor SPICE deck."""
    thermal_volts = BOLTZMANN_EV * (temperature_c + 273.15)
    return 20 / math.log(10) * (plus_v - minus_v) / (2 * thermal_volts)


def measure_gain(sweep, output):
    if (len(sweep) != 3 or len(output) != 3 or not all(map(math.isfinite, (*sweep, *output)))
            or not sweep[0] < 0 or sweep[1] != 0
            or not math.isclose(sweep[0], -sweep[2], rel_tol=1e-9)):
        raise ValueError("Use three finite, centered signed current points.")
    # Vmeasure's positive reference is current flowing out of the VCA pin.
    # Remove the offset by measuring the slope across symmetric injections.
    gain = -(output[2] - output[0]) / (sweep[2] - sweep[0])
    if not math.isfinite(gain) or gain <= 0:
        raise ValueError("The signed gain has the wrong polarity or is nonfinite.")
    return 20 * math.log10(gain)


def probe(model, temperature_c, plus_v, minus_v, amplitude_ua):
    if sha256(model).hexdigest() != MODEL_SHA256:
        raise ValueError("The 4301 macro digest does not match the pinned revision.")
    lib = load_spice()
    assert lib.ngSpice_Init(*([None] * 7)) == 0
    lib.ngGet_Vec_Info.argtypes = [c.c_char_p]
    lib.ngGet_Vec_Info.restype = c.POINTER(Vec)
    lib.ngSpice_Circ.argtypes = [c.POINTER(c.c_char_p)]
    rows = [
        b"THAT 4301 VCA static current derivative", *model.splitlines(),
        b"Vpos vp 0 15", b"Vneg vn 0 -15",
        f"Vep ecplus 0 {plus_v:.17g}".encode(),
        f"Vem ecminus 0 {minus_v:.17g}".encode(),
        b"Idrive 0 vcin 0", b"Vmeasure vcout 0 0",
        # SYM tracks EC+ as in the datasheet's gain-constant test conditions.
        b"Xvca vcin ecplus ecminus ecplus vp vn vcout 0 4301VCA",
        b".options reltol=1e-8 abstol=1e-13 vntol=1e-10",
        f".temp {temperature_c}".encode(),
        f".dc Idrive -{amplitude_ua}u {amplitude_ua}u {amplitude_ua}u".encode(), b".end",
    ]
    assert lib.ngSpice_Circ((c.c_char_p * (len(rows) + 1))(*rows, None)) == 0
    try:
        assert lib.ngSpice_Command(b"run") == 0

        def vector(*names):
            for name in names:
                handle = lib.ngGet_Vec_Info(name)
                if handle and handle.contents.real:
                    item = handle.contents
                    assert item.length == 3
                    return list(item.real[:item.length])
            raise ValueError("Missing SPICE measurement vector.")

        sweep = vector(b"i-sweep")
        expected = [-amplitude_ua * 1e-6, 0., amplitude_ua * 1e-6]
        assert all(math.isclose(x, y, rel_tol=1e-12, abs_tol=1e-15)
                   for x, y in zip(sweep, expected, strict=True))
        output = vector(b"i(vmeasure)", b"vmeasure#branch")
        return measure_gain(sweep, output)
    finally:
        assert lib.ngSpice_Command(b"destroy all") == 0


def bench(model):
    conditions = {}
    for temp in (27, 55):
        cases = {}
        for label, (plus, minus) in CONTROL_CASES.items():
            near, wide = (probe(model, temp, plus, minus, ua) for ua in (10, 25))
            theory = analytic_gain_db(plus, minus, temp)
            assert abs(near - theory) < .10 and abs(near - wide) < .03
            cases[label] = {
                "ec_plus_v": plus, "ec_minus_v": minus, "gain_db": near,
                "gain_25ua_db": wide, "two_junction_theory_db": theory,
            }
        nominal = cases["unity"]["gain_db"]
        assert abs(cases["common_mode"]["gain_db"] - nominal) < .01
        assert abs(cases["split_boost"]["gain_db"] - cases["boost"]["gain_db"]) < .01
        correct = cases["cut"]["gain_db"]
        swapped = cases["boost"]["gain_db"]
        assert correct < -9 and swapped > 9
        conditions[str(temp)] = {
            "cases": cases, "exchanged_control_ports_delta_db": swapped - correct,
            "cut_mv_per_db": 65 / abs(correct - nominal),
        }
    assert conditions["55"]["cut_mv_per_db"] > conditions["27"]["cut_mv_per_db"]
    return conditions


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original_zip", type=Path)
    measured = bench(pinned_model(parser.parse_args().original_zip))
    print(json.dumps({
        "scope": "unmodified vendor VCA component; authored static DC probe, not a compressor or physical measurement",
        "vendor_archive_sha256": ARCHIVE_SHA256, "model_sha256": MODEL_SHA256,
        "temperatures_c": measured,
    }, indent=2))


if __name__ == "__main__":
    main()
