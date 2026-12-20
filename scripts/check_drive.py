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
    cases = [(0.01, 1, 27, 0, 0), (0.25, 1, 27, 0, 0),
             (0.015, 0.5, 10, 0, 0), (0.01, 1.5, 45, 0, 0),
             (0.02, 1, 27, 0, 50), (0.1, 1, 27, 100, 100),
             (0.25, 1.5, 45, 470, 200), (0.05, 0.5, 10, 220, 400)]
    for peak, tail, temp, re, beta in cases:
        stimulus = peak * np.sin(2 * np.pi * 110 * time)
        # The digital kernel holds each sample until the next clock edge.
        knots = [f"+ {t:.16g} {v:.16g} {t+1/RATE-1e-10:.16g} {v:.16g}" for t, v in zip(time, stimulus)]
        source = "VIN in 0 PWL(\n" + "\n".join(knots) + "\n+ )"
        circuit = deck.replace("VIN in 0 DC 0 SIN(0 0.1 110)", source)
        circuit = circuit.replace("2*(v(right)", "3*(v(right)") if peak > .1 else circuit
        circuit = circuit.replace("emit 0 1m", f"emit 0 {tail}m").replace(".temp 27", f".temp {temp}")
        if beta:
            circuit = circuit.replace("BF=1e6", f"BF={beta}")
        if re:
            for i in (1, 2):
                pin = "in" if i == 1 else "0"
                circuit = circuit.replace(f" {pin} emit MATCHED", f" {pin} e{i} MATCHED\nRE{i} e{i} emit {re}")
        gain = 3 if peak > .1 else 2
        t, volts, t_pair, pair = simulate(circuit, "tran 0.5u 20m", "v(out) v(right,left)")
        assert t[-1] >= .02 and np.all(np.diff(t) > 0)
        assert np.array_equal(t, t_pair)
        # OUT follows the RC state at the end of a sample. The unfiltered pair
        # must be sampled inside the hold, away from the next input edge.
        reference = np.array([np.interp(time + 1/RATE, t, volts),
                              np.interp(time + 0.5/RATE, t, pair)])
        program = """
const kernel = {exp:Math.exp,tanh:Math.tanh};
new Function(require('node:fs').readFileSync(0,'utf8')).call(kernel);

const {samples, gain, tail, temp, re, beta} = JSON.parse(process.argv[1]);
console.log(JSON.stringify([0, 1].map(probe => {
  const state = kernel.Differential_drive_transistor_init();
  return samples.map(x => kernel.Differential_drive_transistor(state,x,4700,gain,1e-8,probe,temp,tail,re,beta,48000));
})));
"""
        data = json.dumps({"samples": stimulus.tolist(), "gain": gain, "tail": tail, "temp": temp, "re": re, "beta": beta})
        actual = np.array(json.loads(subprocess.check_output(["node", "-e", program, data], input=code, text=True)))
        error = actual - reference
        out, collector = error
        print(f"Re {re}, beta {beta or 'ideal'}, {tail} mA, {temp} C, {peak} V peak, gain {gain}, {len(out)} samples, OUT peak {max(abs(out)):.6g} V, pair peak {max(abs(collector)):.6g} V")
        assert np.max(np.abs(error)) < .005
        if gain == 3 and not re:
            assert max(actual[0]) > 4.99 and min(actual[0]) < -4.99


if __name__ == "__main__":
    compare()
