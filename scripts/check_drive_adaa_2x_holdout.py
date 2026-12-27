"""Independent new numeric stimuli for the authored causal 2× ADAA lab."""
import ctypes as c
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from circuit2dsp.spice_runtime import load_spice
from scripts.check_drive_adaa_2x_stream import WARMUP_PERIODS, build, render
from scripts.check_drive_nyquist_alias import FS, LIMITS, N, ORDERS, db_power, fold
from scripts.check_factory_drive import Vec

# Frozen before first execution; no sweep/search selecting these cases.
PROBES = ((157, .93), (249, 1.6))
REFERENCE = (
    "Independent ideal native junctions at 27 C",
    "Vin in 0 0",
    "Rseries in out 4.7k",
    "Dpos out 0 DiRef",
    "Dneg 0 out DiRef",
    ".model DiRef D(IS=2e-9 N=1.8)",
    ".temp 27",
    ".options tnom=27 gmin=1e-15 reltol=1e-9 abstol=1e-14 vntol=1e-10",
)


def native_dc(step):
    spice = load_spice()
    if spice.ngSpice_Init(*([None]*7)) != 0:
        raise RuntimeError("Could not initialize the native DC oracle.")
    spice.ngGet_Vec_Info.argtypes = [c.c_char_p]
    spice.ngGet_Vec_Info.restype = c.POINTER(Vec)
    lines = (*REFERENCE, f".dc vin -2 2 {step}", ".end")
    source = (c.c_char_p * (len(lines)+1))(*(line.encode("ascii") for line in lines), None)
    if spice.ngSpice_Circ(source) != 0:
        raise RuntimeError("Could not load the native DC oracle.")
    try:
        if spice.ngSpice_Command(b"run") != 0:
            raise RuntimeError("Native DC oracle execution failed.")
        vectors = []
        for name in (b"in", b"out"):
            pointer = spice.ngGet_Vec_Info(name)
            if not pointer:
                raise ValueError("Native DC sweep vector is missing.")
            v = pointer.contents
            vectors.append(np.ctypeslib.as_array(v.real, shape=(v.length,)).copy())
    finally:
        if spice.ngSpice_Command(b"destroy all") != 0:
            raise RuntimeError("Could not reset the native DC oracle.")
    x, y = vectors
    if not np.allclose(x, np.linspace(-2, 2, round(4/step)+1), atol=1e-10, rtol=0):
        raise ValueError("Native DC sweep does not match the declared table.")
    if not np.isfinite(y).all() or not (np.diff(y) > 0).all():
        raise ValueError("Nonfinite or nonmonotonic reference.")
    return x, y


def design_probe(bin_number, amplitude, factor=1):
    return amplitude * np.sin(2 * np.pi * bin_number * np.arange(N*factor)/(N*factor))


def result():
    # Isolate clock refinement from dc-table refinement: same table for
    # the former; same 64x clock for the latter.
    coarse_dc, refined_dc = native_dc(.005), native_dc(.0025)
    measurements = []
    with TemporaryDirectory(prefix="c2d-adaa-holdout-") as tmp:
        lib, compiled_sha = build(Path(tmp))
        lib.drive_transfer.argtypes, lib.drive_transfer.restype = [c.c_double], c.c_double
        for center, amp in PROBES:
            folds = [fold(k*center) for k in ORDERS]
            if 3*center <= N//2 or len(set(folds)) != len(folds) or {0, center, N//2}.intersection(folds):
                raise ValueError("Predeclared holdout is not spectrally separable.")

            def projected(factor, table):
                high = np.interp(design_probe(center, amp, factor), *table)
                return abs(np.fft.rfft(high)[:N//2+1] / len(high))**2

            coarse_time = projected(32, refined_dc)
            coarse_table = projected(64, coarse_dc)
            reference = projected(64, refined_dc)
            time_refinement = abs(db_power(reference[center]/coarse_time[center]))
            table_refinement = abs(db_power(reference[center]/coarse_table[center]))
            reference_floor = db_power(sum(reference[folds])/reference[center])

            probe = design_probe(center, amp)
            raw = np.array([lib.drive_transfer(x) for x in probe])
            state = lib.stream_create()
            if not state:
                raise MemoryError("Cannot allocate the laboratory causal stream.")
            try:
                full = render(lib, state, np.tile(probe, WARMUP_PERIODS + 1), (64,))
            finally:
                lib.stream_delete(state)
            raw, causal = (abs(np.fft.rfft(x) / N)**2 for x in (raw, full[-N:]))
            fold_ratio = db_power(sum(raw[folds])/raw[center]) - db_power(sum(causal[folds])/causal[center])
            fold_absolute = db_power(sum(raw[folds])/sum(causal[folds]))
            loss = -db_power(causal[center]/reference[center])
            measurements.append({
                "bin": center, "hz": center*FS/N, "amplitude_v": amp, "folded_bins": folds,
                "relative_reduction_db": fold_ratio, "absolute_reduction_db": fold_absolute,
                "fundamental_loss_db": loss, "clock_refinement_db": time_refinement,
                "dc_table_refinement_db": table_refinement, "projected_folded_floor_dbc": reference_floor,
                "gates": {
                    "refinement": max(time_refinement, table_refinement) <= LIMITS["refinement_db_max"],
                    "separation": reference_floor < LIMITS["reference_folded_dbc_max"],
                    "relative_reduction": fold_ratio > LIMITS["alias_reduction_db_min"],
                    "fundamental_retention": loss <= LIMITS["fundamental_loss_db_max"],
                },
            })
    return {"scope": "novel_numeric_stimuli_same_owned_circuit", "status": "matched" if
            all(all(row["gates"].values()) for row in measurements) else "not_matched",
            "compiled_c_sha256": compiled_sha, "warmup_frames": WARMUP_PERIODS*N,
            "limits": LIMITS, "probes": measurements, "hardware": "not_run"}


if __name__ == "__main__":
    receipt = result()
    print(json.dumps(receipt, indent=2))
    raise SystemExit(0 if receipt["status"] == "matched" else 1)
