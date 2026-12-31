"""Independent ideal BMC068 five-input/two-output source matrix diagnostic."""
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
import numpy as np

from circuit2dsp.circuit_catalog import load_record
from circuit2vult.automatic import convert
from scripts.report_rc_fidelity import render_filter
from scripts.spice_decks import ac_responses

MASKS = tuple(product((False, True), repeat=5))
STIMULI = np.array([[0, .04, -.02, .03], [0, -.03, .02, .01],
                    [0, .04, .025, -.01], [0, -.02, -.035, -.04],
                    [0, .01, -.04, .02]])


def deck(mask, driver):
    """Actual five independent jack arms, paired loaded outputs, no collapsed branch."""
    if driver is not None and not mask[driver]:
        raise ValueError("Only a patched input may supply a basis voltage.")
    lines = [".netlist"]
    for n, plugged in enumerate(mask):
        if plugged:
            lines.append(f"Vpatch{n} jack{n} {'in' if n == driver else '0'} 0")
        lines.extend((f"Rshunt{n} jack{n} 0 100000", f"Rarm{n} jack{n} sum 100000"))
    lines.extend(("Rfeedback first sum 100000", "O1 first sum 0",
                  "Rsecond first sum2 100000", "Rfeedback2 second sum2 100000",
                  "O2 second sum2 0", "Riso1 first neg 1000", "Riso2 second pos 1000",
                  "Rload1 neg 0 100000", "Rload2 pos 0 100000", ".end"))
    return "\n".join(lines)


class UnityMixerInputMatrixTest(TestCase):
    def test_all_patch_states_and_both_signed_outputs(self):
        variants = {"00000-idle": deck(MASKS[0], None)}
        for mask in MASKS[1:]:
            bits = "".join("1" if bit else "0" for bit in mask)
            for driver, plugged in enumerate(mask):
                if plugged:
                    variants[f"{bits}-{driver}"] = deck(mask, driver)
        self.assertEqual(len(variants), 81)
        oracle = ac_responses(variants, [20, 1000, 20000], probes=("neg", "pos"))
        self.assertLess(np.max(np.abs(oracle["00000-idle"])), 1e-12)
        for key in variants.keys() - {"00000-idle"}:
            self.assertLess(np.max(np.abs(np.asarray(oracle[key]) - [-100/101, 100/101])), 1e-7)

        # The shipped catalog examples are mono, so apply each compiled
        # stage to the aggregate of independently specified input streams.
        # This diagnostic is not a native five-input/two-output ABI test.
        aggregate = np.asarray([np.sum(STIMULI[np.asarray(mask)], axis=0)
                                for mask in MASKS])
        with TemporaryDirectory() as tmp:
            for i, polarity in enumerate(("negative", "positive")):
                src = Path(tmp) / f"{polarity}.cir"
                src.write_text(load_record(f"bmc068-{polarity}")["studio"]["netlist"]+"\n")
                out = Path(tmp) / polarity
                self.assertEqual(convert(src, out)["status"], "passed")
                values, _ = render_filter((out / "Circuit.vult").read_text(), aggregate.ravel())
                values = values.reshape(aggregate.shape)
                for index, mask in enumerate(MASKS):
                    bits = "".join("1" if bit else "0" for bit in mask)
                    target = np.zeros(4)
                    for driver, plugged in enumerate(mask):
                        if plugged:
                            target += oracle[f"{bits}-{driver}"][1][i].real * STIMULI[driver]
                    self.assertLess(np.max(np.abs(values[index]-target)), 1e-7)
                # A dropped input and an output polarity reversal must be
                # detected even when the resulting individual deck is valid.
                self.assertGreater(np.max(np.abs(values[-1] - values[-2])), .01)
                self.assertGreater(np.max(np.abs(-values[-1] - target)), .01)
