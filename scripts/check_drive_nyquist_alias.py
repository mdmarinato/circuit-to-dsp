"""Numeric high-frequency alias falsification for the existing C99 drive."""
import ctypes as c
import json
from tempfile import TemporaryDirectory

import numpy as np

from scripts.check_factory_drive import FIXTURE, ORACLE, State, native, reference

N, FS = 512, 48000
BINS = (137, 199, 233)
ORDERS = (3, 5, 7, 9)
LIMITS = {"alias_reduction_db_min": 1, "fundamental_loss_db_max": 12,
          "refinement_db_max": .05, "reference_folded_dbc_max": -100}


def db_power(p):
    return float(10 * np.log10(max(p, np.finfo(float).tiny)))


def fold(bin_number):
    return abs((bin_number + N // 2) % N - N // 2)


def run():
    vin, out = reference(ORACLE)
    runs = []
    with TemporaryDirectory(prefix="c2d-adaa-numeric-") as root:
        lib, generated_sha256 = native(root, FIXTURE.read_bytes(), "owned-drive-probe")
        for center in BINS:
            folds = [fold(k * center) for k in ORDERS]
            # All harmonics beyond the fundamental are above Nyquist;
            # actual folded residues must also be distinct within our probes.
            assert 3 * center > N // 2 and len(set(folds)) == len(folds)
            assert not {0, center, N // 2}.intersection(folds)
            targets = []
            for rate_factor in (32, 64):
                phase = 2 * np.pi * center * np.arange(N * rate_factor) / (N * rate_factor)
                analog = np.interp(1.3 * np.sin(phase), vin, out)
                targets.append(np.fft.rfft(analog)[:N//2+1] / (N * rate_factor))
            coarse, fine = targets
            refinement = abs(db_power(abs(fine[center]/coarse[center])**2))
            reference_folded = db_power(np.sum(abs(fine[folds])**2)/abs(fine[center])**2)

            probe = 1.3 * np.sin(2 * np.pi * center * np.arange(N + 1) / N)
            state = State()
            aa = np.array([lib.drive_next(c.byref(state), sample) for sample in probe])[1:]
            raw = np.array([lib.drive_transfer(sample) for sample in probe[1:]])
            aa_power, raw_power = (abs(np.fft.rfft(wave) / N)**2 for wave in (aa, raw))

            def relative(power, bins):
                return db_power(np.sum(power[bins]) / power[center])

            others = np.arange(1, N // 2 + 1)
            others = others[others != center]
            aa_folds, raw_folds = relative(aa_power, folds), relative(raw_power, folds)
            drop = -db_power(aa_power[center] / abs(fine[center])**2)
            gates = {"reference_refines": refinement <= LIMITS["refinement_db_max"],
                     "reference_separates_folds": reference_folded < LIMITS["reference_folded_dbc_max"],
                     "alias_reduction": raw_folds-aa_folds > LIMITS["alias_reduction_db_min"],
                     "fundamental_retention": drop <= LIMITS["fundamental_loss_db_max"]}
            runs.append({"bin": center, "hz": center * FS / N, "folded_bins": folds,
                         "folded_mutant_dbc": raw_folds, "folded_adaa_dbc": aa_folds,
                         "folded_alias_reduction_db": raw_folds-aa_folds,
                         "folded_absolute_reduction_db": db_power(np.sum(raw_power[folds]) /
                                                                   np.sum(aa_power[folds])),
                         "alias_margin_db": raw_folds-aa_folds-LIMITS["alias_reduction_db_min"],
                         "retention_margin_db": LIMITS["fundamental_loss_db_max"]-drop,
                         "fundamental_loss_db": drop, "all_residue_adaa_dbc": relative(aa_power, others),
                         "all_residue_mutant_dbc": relative(raw_power, others),
                         "reference_refinement_db": refinement, "reference_folded_dbc": reference_folded,
                         "gates": gates})
    return {"scope": "owned_antiparallel_adaa_numeric_only", "limits": LIMITS,
            "generated_c_sha256": generated_sha256, "rates_hz": [FS, 32*FS, 64*FS],
            "runs": runs, "status": "matched" if all(all(r["gates"].values()) for r in runs) else "not_matched"}


if __name__ == "__main__":
    result = run()
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result["status"] == "matched" else 1)
