"""Qualify the isolated Schmitt worklet against generated C and an FFT oracle."""

import argparse
from hashlib import sha256
from http.server import ThreadingHTTPServer
import json
import numpy as np
from pathlib import Path
import subprocess
import sys
from threading import Thread

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app import ConverterHandler


class LocalHarness(ConverterHandler):
    """Make experimental modules available only to this loopback test server."""

    def do_GET(self):
        if self.route in ("/schmitt-dsp.mjs", "/schmitt-worklet.mjs"):
            self.reply(200, "text/javascript; charset=utf-8",
                       (ROOT / "web" / self.route[1:]).read_bytes())
            return
        super().do_GET()


def spectrum(y, rate, frequency):
    """Measure pitch independently from out-of-harmonic energy."""
    if len(y) != rate:
        raise ValueError("Expected a coherent second of audio.")
    t = np.arange(rate) / rate
    phasors = (y * np.exp(-2j * np.pi * frequency * t)).reshape(10, rate // 10).sum(axis=1)
    # The ten short windows reveal a steady phase slope caused by a pitch bias.
    slope = np.polyfit((np.arange(10) + .5) / 10, np.unwrap(np.angle(phasors)), 1)[0]
    ppm = float(slope / (2 * np.pi * frequency) * 1e6)
    bins = np.abs(np.fft.rfft(y)) ** 2
    total = float(bins.sum())
    bins[frequency: int(.45 * rate) + 1: frequency] = 0
    remainder = float(bins.sum()) / total
    return {"pitch_error_ppm": ppm, "nominal_residual": remainder}


def audit(out, report):
    rows = []
    expected = {(rate, midi) for rate in (44100, 48000, 96000) for midi in (57, 69, 93)}
    seen = set()
    for row in report["points"]:
        rate, midi = row["rate"], row["midi"]
        if (rate, midi) not in expected or (rate, midi) in seen:
            raise ValueError("Unexpected or duplicate test point.")
        seen.add((rate, midi))
        data = (out / row["file"]).read_bytes()
        y = np.frombuffer(data, dtype="<f4")
        if not np.isfinite(y).all():
            raise AssertionError("Non-finite steady sample.")
        hz = {57: 220, 69: 440, 93: 1760}[midi]
        checks = spectrum(y, rate, hz)
        if abs(checks["pitch_error_ppm"]) > 1 or checks["nominal_residual"] >= 1e-4:
            raise AssertionError(f"Offline sound failed at {rate}/{hz}: {checks}")
        # Sample an above-Nyquist tone so it folds to the inharmonic hz + 19 bin.
        mutant = y + .02 * np.sin(2 * np.pi * (rate - hz - 19) * np.arange(rate) / rate)
        bad = spectrum(mutant, rate, hz)["nominal_residual"]
        if bad < 1e-4:
            raise AssertionError(f"Spectral mutant falsely passed at {rate}/{hz}: {bad}")
        rows.append({**row, "frequency_hz": hz, **checks, "mutant_residual": bad,
                     "steady_sha256": sha256(data).hexdigest()})
    if seen != expected:
        raise AssertionError("Missing browser/native comparisons.")
    return {**report, "points": rows}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, required=True)
    cli.add_argument("--source", type=Path,
                     default=ROOT / "fixtures/factory/schmitt-oscillator.cir")
    args = cli.parse_args()
    git_head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    dirty = bool(subprocess.check_output(["git", "status", "--porcelain"], cwd=ROOT))
    args.out.mkdir()
    with ThreadingHTTPServer(("127.0.0.1", 0), LocalHarness) as server:
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            for mount in ("", "/circuit2vult"):
                out = args.out.resolve() / ("submount" if mount else "root")
                out.mkdir()
                child = subprocess.run([
                    "node", ROOT / "scripts/check_schmitt_worklet.cjs",
                    f"http://127.0.0.1:{server.server_port}{mount}/",
                    args.source.resolve(), out,
                ], cwd=ROOT, capture_output=True, text=True, timeout=110)
                (out / "browser.log").write_text(child.stdout + child.stderr)
                child.check_returncode()
                report = {"git_head": git_head, "dirty": dirty,
                          **audit(out, json.loads(child.stdout))}
                (out / "qualification.json").write_text(json.dumps(report, indent=2) + "\n")
                print(f"{report['browser']} {report['mount']}: 9 offline browser/C comparisons passed.",
                      flush=True)
        finally:
            server.shutdown()
            worker.join()


if __name__ == "__main__":
    main()
