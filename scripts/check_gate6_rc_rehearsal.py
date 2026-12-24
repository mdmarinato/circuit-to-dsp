"""Numerical transfer only; never reads or emits media or physical measurements."""
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
from circuit2vult.automatic import convert
from scripts.report_rc_fidelity import FS, errors, gain_phase, impulse


def main():
    hz = np.array([100, 300, 700, 1100, 1600, 2000, 2500, 3000], dtype=float)
    f_mapped = FS / np.pi * np.tan(np.pi * hz / FS)
    fixture = (Path(__file__).resolve().parents[1] / "fixtures/gate6/loaded-rc.cir").read_bytes()
    if sha256(fixture).hexdigest() != "af290966d31890d519cd375dedf67ddaa5279e5c737b462577510aa45c4918c0":
        raise ValueError("Not the preregistered nominal RC fixture.")
    load_line = b"Rload out 0 10000\n"
    if fixture.count(load_line) != 1:
        raise ValueError("The fixture must contain exactly one declared load.")
    with TemporaryDirectory() as tmp:
        report, computed = {}, {}
        for name, data, gload in (("nominal", fixture, 1 / 10000),
                                  ("open_load", fixture.replace(load_line, b""), 0.0)):
            source, dest = Path(tmp, name + ".cir"), Path(tmp, name)
            source.write_bytes(data)
            receipt = convert(source, dest)
            digest = sha256(data).hexdigest()
            if receipt["status"] != "passed" or receipt["input_sha256"] != digest:
                raise ValueError(f"{name}: conversion did not verify the frozen input.")
            values, kernel_hash = impulse((dest / "Circuit.vult").read_text())
            compiled = np.exp(-2j * np.pi * hz[:, None] * np.arange(len(values)) / FS) @ values
            # Independent KCL: (Vin − Vout)/Rseries = Vout*(gload + jωC).
            exact = lambda f: 1 / (1 + 1000 * (gload + 2j * np.pi * f * 100e-9))
            m = errors(compiled, exact(f_mapped))
            u = errors(compiled, exact(hz))
            if not (m["max_gain_db"] <= .001 and m["max_phase_deg"] <= .01):
                raise ValueError(f"{name}: mapped implementation check failed: {m}")
            if not (u["max_gain_db"] <= .35 and u["max_phase_deg"] <= 2):
                raise ValueError(f"{name}: scale of discretization invalidates the proposed band: {u}")
            report[name] = dict(input_sha256=digest, kernel_sha256=kernel_hash, dc=float(sum(values)),
                                mapped_model_error=m, same_frequency_discretization=u)
            computed[name] = compiled
        delta = float(gain_phase([computed["open_load"][0] / computed["nominal"][0]])[0][0])
        if not delta > .50:
            raise ValueError("The omitted load was not distinguishable at 100 Hz.")
    print(json.dumps(dict(scope="software_only", hardware="not_run", fs=FS,
                          frequencies_hz=hz.tolist(), open_load_delta_100hz_db=delta, **report),
                     indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
