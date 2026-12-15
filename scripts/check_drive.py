"""Compare the compiled matched-pair model with ngspice at 48 kHz."""
from pathlib import Path
import json
import subprocess
import numpy as np

from check_bmc011 import simulate, spice

ROOT = Path(__file__).resolve().parents[1]
RATE = 48000


def compare():
    spice.ngSpice_Command(b"set numdgt=16")
    deck = (ROOT / "examples/differential_drive.sp").read_text()
    code = subprocess.check_output([ROOT / "node_modules/.bin/vultc", "-jscode", "-samplerate",
                                    str(RATE), ROOT / "web/references/differential_drive.vult"], text=True)
    time = np.arange(960) / RATE
    for peak in (0.01, 0.25):
        stimulus = peak * np.sin(2 * np.pi * 110 * time)
        # The digital kernel holds each sample until the next clock edge.
        knots = [f"+ {t:.16g} {v:.16g} {t+1/RATE-1e-10:.16g} {v:.16g}" for t, v in zip(time, stimulus)]
        source = "VIN in 0 PWL(\n" + "\n".join(knots) + "\n+ )"
        circuit = deck.replace("VIN in 0 DC 0 SIN(0 0.1 110)", source)
        circuit = circuit.replace("2*(v(right)", "3*(v(right)") if peak > .1 else circuit
        gain = 3 if peak > .1 else 2
        t, volts = simulate(circuit, "tran 0.5u 20m", "v(out)")
        assert t[-1] >= .02 and np.all(np.diff(t) > 0)
        reference = np.interp(time + 1/RATE, t, volts)
        program = """
const kernel = {exp:Math.exp};
new Function(require('node:fs').readFileSync(0,'utf8')).call(kernel);
const state = kernel.Differential_drive_drive_init();
const {samples, gain} = JSON.parse(process.argv[1]);
console.log(JSON.stringify(samples.map(x => kernel.Differential_drive_drive(state,x,4700,gain,1e-8,0))));
"""
        data = json.dumps({"samples": stimulus.tolist(), "gain": gain})
        actual = np.array(json.loads(subprocess.check_output(["node", "-e", program, data], input=code, text=True)))
        error = actual - reference
        print(f"{peak} V peak, gain {gain}, {len(error)} samples, RMS {np.mean(error**2)**.5:.6g} V, peak {max(abs(error)):.6g} V")
        assert max(abs(error)) < .005
        if gain == 3:
            assert max(actual) > 4.99 and min(actual) < -4.99


if __name__ == "__main__":
    compare()
