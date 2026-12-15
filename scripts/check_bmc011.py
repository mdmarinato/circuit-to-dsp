"""Compare the BMC011 Vult reference with ngspice at nominal supply."""
import argparse
import ctypes
import json
from pathlib import Path
import sys
import subprocess
import tempfile
import wave

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from circuit2dsp.spice_runtime import load_spice
from circuit2dsp.bmc011 import NETLIST

FIXTURE = (ROOT / "fixtures/barton/bmc011.cir").read_text()
MODEL = ROOT / "web/references/bmc011_wave_animator.vult"
LFO_SETTINGS = (50000, 200000, 600000)
MIX_SETTINGS = ((-2.4, 0.4, 2.1), (2.5, -1.5, -0.25), (0.25, 1.25, -3.25))
SAMPLE_RATE = 48000

spice = load_spice()

@ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_void_p)
def spice_log(message, _identifier, _userdata):
    if message.startswith(b"stderr"):
        print(message.decode())
    return 0


spice.ngSpice_Init(spice_log, None, None, None, None, None, None)


def simulate(deck, analysis, output):
    with tempfile.TemporaryDirectory() as directory:
        circuit = Path(directory) / "case.cir"
        data = Path(directory) / "output.txt"
        circuit.write_text(deck)
        for command in (f"source {circuit}", analysis, f"wrdata {data} {output}"):
            if spice.ngSpice_Command(command.encode()):
                raise RuntimeError(f"ngspice failed: {command}")
        return np.loadtxt(data).T


def crossing_rate(time, triangle):
    crossings = (triangle[:-1] < 0) & (triangle[1:] >= 0)
    edges = time[:-1][crossings] + (
        -triangle[:-1][crossings]
        * np.diff(time)[crossings]
        / np.diff(triangle)[crossings]
    )
    if len(edges) < 3:
        raise RuntimeError("Too few LFO cycles")
    return 1 / np.mean(np.diff(edges))


def write_wav(path, voltage):
    with wave.open(str(path), "wb") as audio:
        audio.setparams((1, 2, SAMPLE_RATE, 0, "NONE", "not compressed"))
        audio.writeframes(np.rint(np.asarray(voltage) * (32767 / 11)).astype("<i2").tobytes())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audio-dir", type=Path, help="write matched dry and Vult WAV previews")
    args = parser.parse_args()
    time, output = simulate(NETLIST.read_text(), "tran 20u 30m uic", "v(out)")
    assert time[-1] >= 0.03 and np.isfinite(output).all() and np.ptp(output) > 1
    print("Pin-mapped netlist: transient reaches 30 ms with a varying output")
    sweeps = [
        simulate(
            f"{FIXTURE}\nVIN in 0 0\nVA a 0 {a}\nVB b 0 {b}\nVC c 0 {c}\nX in a b c out animator\n.end\n",
            "dc vin -4.97 5.03 0.05",
            "v(out)",
        )
        for a, b, c in MIX_SETTINGS
    ]
    model_js = subprocess.check_output(
        [ROOT / "node_modules/.bin/vultc", "-jscode", "-samplerate", str(SAMPLE_RATE), MODEL],
        text=True,
    )
    with tempfile.TemporaryDirectory() as directory:
        compiled = Path(directory) / "model.cjs"
        compiled.write_text(model_js)
        result = subprocess.check_output(
            ["node", "-e", """
const model = require(process.argv[1]);
model.abs = Math.abs;
model.real = Number;
const { sweeps, rate, render } = JSON.parse(process.argv[2]);
const context = model.Bmc011_wave_animator_process_init();
const crossings = [[], [], []];
const previous = [context.phaseA, context.phaseB, context.phaseC];
const dry = [];
const wet = [];
let energy = 0;
for (let i = 0; i < rate * 13; i++) {
  const input = 3 * Math.sin(2 * Math.PI * 110 * i / rate);
  const sample = model.Bmc011_wave_animator_process(context, input);
  if (render && i < 4 * rate) {
    dry.push(input);
    wet.push(sample);
  }
  energy += sample * sample;
  [context.phaseA, context.phaseB, context.phaseC].forEach((phase, index) => {
    if (phase < previous[index]) crossings[index].push((i + 1) / rate);
    previous[index] = phase;
  });
}
model.Bmc011_wave_animator_controlChange(context, 20, 127, 0);
model.Bmc011_wave_animator_process(context, 0);
if (Math.abs(context.potA - 950000) > 0.01)
  throw Error("Process did not preserve the MIDI setting");
console.log(JSON.stringify({
  output: sweeps.map(([levels, voltages]) => voltages.map(v => model.Bmc011_wave_animator_mix(v, ...levels))),
  rates: crossings.map(edges => (edges.length - 1) / (edges.at(-1) - edges[0])),
  dry, wet,
  rms: Math.sqrt(energy / (rate * 13)),
}));
""", str(compiled), json.dumps({
                "sweeps": [(levels, voltage.tolist()) for levels, (voltage, _) in zip(MIX_SETTINGS, sweeps)],
                "rate": SAMPLE_RATE,
                "render": args.audio_dir is not None,
            })],
            text=True,
        )
    actual = json.loads(result)
    error = np.asarray(actual["output"]) - np.asarray([output for _, output in sweeps])
    peak = np.max(np.abs(error))
    rms = np.sqrt(np.mean(error ** 2))
    print(f"Mixer: {error.size} points, {rms:.4f} V RMS error, {peak:.4f} V peak error")
    assert peak < 0.15
    assert 0.1 < actual["rms"] < 11
    for pot, vult_rate in zip(LFO_SETTINGS, actual["rates"]):
        time, triangle = simulate(
            f"{FIXTURE}\nXlfo triangle integrator_schmitt Rpot={pot}\n.end\n",
            "tran 250u 13 uic", "v(triangle)"
        )
        reference = crossing_rate(time, triangle)
        print(f"{pot / 1000:g} kΩ: ngspice {reference:.5f} Hz, Vult {vult_rate:.5f} Hz")
        assert abs(vult_rate / reference - 1) < 0.005

    if args.audio_dir:
        args.audio_dir.mkdir(parents=True, exist_ok=True)
        write_wav(args.audio_dir / "bmc011-dry.wav", actual["dry"])
        write_wav(args.audio_dir / "bmc011-vult.wav", actual["wet"])


if __name__ == "__main__":
    main()
