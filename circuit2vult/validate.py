#!/usr/bin/env python3
"""Report measured comparisons and identify blocks that could not be validated."""

import json
import sys
import subprocess
import tempfile
import os
import numpy as np
from pathlib import Path
from typing import Dict, List, Any, Tuple, Optional
from dataclasses import dataclass, asdict
from collections import defaultdict

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from circuit2dsp.circuit_graph import to_netlist
from circuit2dsp.converter import analyze_netlist
from scripts.report_rc_fidelity import (IMPLEMENTATION_LIMITS, SAMPLES, digest, errors, render_filter,
                                        within_implementation_limits)
from scripts.spice_decks import ac_responses, diode_traces


@dataclass
class ValidationResult:
    """Measured validation result for a circuit block."""
    bloco: str
    teste: str  # 'dc', 'ac', 'tran'
    erro_db: Optional[float]
    correlacao: Optional[float]
    rmse: float
    max_diff: float
    passou: bool
    detalhes: Dict = None


class VultValidator:
    """Compare Vult and SPICE measurements."""
    
    def __init__(self, vult_dir: Path, spice_dir: Path, sample_rate: float = 48000.0):
        self.vult_dir = vult_dir
        self.spice_dir = spice_dir
        self.sample_rate = sample_rate
        self.dt = 1.0 / sample_rate
        
        self.vultc_path = self._find_vultc()
        self.ngspice_path = self._find_ngspice()
    
    def _find_vultc(self) -> Optional[str]:
        """Locate the Vult compiler."""
        for path in ["vultc", "vult", "/usr/local/bin/vultc", "/opt/vult/bin/vultc"]:
            try:
                result = subprocess.run([path, "--version"], capture_output=True, timeout=5)
                if result.returncode == 0:
                    return path
            except:
                pass
        return None
    
    def _find_ngspice(self) -> Optional[str]:
        """Locate ngspice."""
        for path in [
            "ngspice",
            "ngspice_con.exe",
            r"C:\tools\ngspice\Spice64\bin\ngspice_con.exe",
            r"C:\Program Files\ngspice\bin\ngspice_con.exe",
            "/usr/bin/ngspice",
            "/usr/local/bin/ngspice",
        ]:
            try:
                result = subprocess.run([path, "--version"], capture_output=True, timeout=5)
                if result.returncode == 0:
                    return path
            except:
                continue
        return None
    
    def compile_vult(self, vult_file: Path, output_c: Path) -> Tuple[bool, str]:
        """Compile Vult to C."""
        if not self.vultc_path:
            return False, "vultc not found"
        
        try:
            cmd = [self.vultc_path, "-o", str(output_c), str(vult_file)]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            return result.returncode == 0, result.stdout + result.stderr
        except Exception as e:
            return False, f"Vult compilation failed: {e}"
    
    def run_spice_simulation(self, cir_file: Path, output_raw: Path) -> Tuple[bool, str]:
        """Run a SPICE simulation."""
        if not self.ngspice_path:
            return False, "ngspice not found"
        
        try:
            cmd = [self.ngspice_path, "-b", "-r", str(output_raw), str(cir_file)]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
            return result.returncode == 0, result.stdout + result.stderr
        except Exception as e:
            return False, f"SPICE simulation failed: {e}"
    
    def compare_dc(self, spice_dc: Dict[str, float], vult_dc: Dict[str, float]) -> ValidationResult:
        """Compare DC operating points."""
        if not spice_dc or spice_dc.keys() != vult_dc.keys():
            raise ValueError("DC comparison requires measurements for the same nonempty set of nodes.")
        all_nodes = spice_dc.keys()
        
        errors = []
        for node in all_nodes:
            v_spice = spice_dc[node]
            v_vult = vult_dc[node]
            diff = abs(v_spice - v_vult)
            rel_err = diff / max(abs(v_spice), 1e-6)
            errors.append((node, v_spice, v_vult, diff, rel_err))
        
        max_diff = max(e[3] for e in errors) if errors else 0
        avg_rel = np.mean([e[4] for e in errors]) if errors else 0
        erro_db = 20 * np.log10(max(avg_rel, 1e-10))
        
        return ValidationResult(
            bloco="", teste="dc", erro_db=erro_db, correlacao=1-avg_rel,
            rmse=np.sqrt(np.mean([e[3]**2 for e in errors])) if errors else 0,
            max_diff=max_diff, passou=erro_db < -20,  # Below -20 dB corresponds to less than 10% error.
            detalhes={"nodes": errors}
        )
    
    def compare_ac(self, spice_ac: List[Tuple[float, complex]], 
                   vult_ac: List[Tuple[float, complex]]) -> ValidationResult:
        """Compare frequency response magnitudes in decibels."""
        if not spice_ac or not vult_ac:
            raise ValueError("AC comparison requires both frequency responses.")
        
        # Match frequency grids.
        spice_freqs = np.array([f for f, _ in spice_ac])
        spice_mag = np.array([20*np.log10(max(abs(h), 1e-12)) for _, h in spice_ac])
        
        vult_freqs = np.array([f for f, _ in vult_ac])
        vult_mag = np.array([20*np.log10(max(abs(h), 1e-12)) for _, h in vult_ac])
        
        # Interpolate Vult results at the SPICE frequencies.
        vult_mag_interp = np.interp(spice_freqs, vult_freqs, vult_mag)
        
        diff_db = np.abs(spice_mag - vult_mag_interp)
        max_diff = np.max(diff_db)
        rmse = np.sqrt(np.mean(diff_db**2))
        correlacao = np.corrcoef(spice_mag, vult_mag_interp)[0,1]
        
        return ValidationResult(
            bloco="", teste="ac", erro_db=rmse, correlacao=correlacao,
            rmse=rmse, max_diff=max_diff, passou=rmse < 3.0,  # Below 3 dB RMSE
            detalhes={"freqs": spice_freqs.tolist(), "diff_db": diff_db.tolist()}
        )
    
    def compare_tran(self, spice_tran: List[Tuple[float, float]], 
                     vult_tran: List[Tuple[float, float]]) -> ValidationResult:
        """Compare transient responses."""
        if not spice_tran or not vult_tran:
            raise ValueError("Transient comparison requires both waveforms.")
        
        spice_t = np.array([t for t, _ in spice_tran])
        spice_v = np.array([v for _, v in spice_tran])
        vult_t = np.array([t for t, _ in vult_tran])
        vult_v = np.array([v for _, v in vult_tran])
        
        # Interpolate.
        vult_v_interp = np.interp(spice_t, vult_t, vult_v)
        
        diff = np.abs(spice_v - vult_v_interp)
        max_diff = np.max(diff)
        rmse = np.sqrt(np.mean(diff**2))
        
        # Normalize by the signal range.
        signal_range = np.max(spice_v) - np.min(spice_v)
        if signal_range > 1e-6:
            norm_rmse = rmse / signal_range
            erro_db = 20 * np.log10(max(norm_rmse, 1e-10))
        else:
            erro_db = 100
        
        correlacao = np.corrcoef(spice_v, vult_v_interp)[0,1] if len(spice_v) > 1 else 0
        
        return ValidationResult(
            bloco="", teste="tran", erro_db=erro_db, correlacao=correlacao,
            rmse=rmse, max_diff=max_diff, passou=erro_db < -20,
            detalhes={"time": spice_t.tolist(), "diff": diff.tolist()}
        )


def parse_spice_raw(raw_file: Path) -> Dict[str, Any]:
    """Parse an ASCII ngspice raw file."""
    result = {
        "dc": {},
        "ac": [],  # (freq, complex)
        "tran": []  # (time, voltage)
    }
    
    try:
        with open(raw_file, 'r') as f:
            content = f.read()
        
        lines = content.split('\n')
        in_dc = False
        in_ac = False
        in_tran = False
        
        for line in lines:
            line = line.strip()
            
            if "DC OPERATING POINT" in line:
                in_dc, in_ac, in_tran = True, False, False
                continue
            elif "AC ANALYSIS" in line or "FREQUENCY" in line:
                in_dc, in_ac, in_tran = False, True, False
                continue
            elif "TRANSIENT ANALYSIS" in line or "TIME" in line:
                in_dc, in_ac, in_tran = False, False, True
                continue
            elif line.startswith("---") or line.startswith("****"):
                in_dc = in_ac = in_tran = False
                continue
            
            if in_dc and line:
                # v(n1) = 2.5
                import re
                m = re.match(r'v\((\w+)\)\s*=\s*([-\d.]+)', line)
                if m:
                    result["dc"][m.group(1)] = float(m.group(2))
            
            # AC and transient raw plots often use the binary format.
            # This parser handles ASCII plots only.
    
    except Exception as e:
        print(f"Could not parse {raw_file}: {e}")
    
    return result


def parse_spice_raw_binary(raw_file: Path) -> Dict[str, Any]:
    """Read the first ngspice binary plot, with variables interleaved by point."""
    result = {"dc": {}, "ac": [], "tran": []}
    fields = {}
    names = []
    with raw_file.open("rb") as stream:
        for line in stream:
            line = line.decode("ascii", errors="replace").strip()
            if line == "Binary:":
                break
            key, separator, value = line.partition(":")
            if separator:
                fields[key] = value.strip()
            elif line and line[0].isdigit():
                names.append(line.split()[1].lower())
        else:
            return result

        points = int(fields.get("No. Points", 0))
        if points <= 0 or not names or len(names) != int(fields.get("No. Variables", 0)):
            return result
        flags = fields.get("Flags", "").split()
        dtype = np.complex128 if "complex" in flags else np.float64
        count = points * len(names)
        if count * np.dtype(dtype).itemsize > raw_file.stat().st_size - stream.tell():
            return result
        samples = np.fromfile(stream, dtype=dtype, count=count)
        if samples.size != count or not np.isfinite(samples).all():
            return result

    traces = samples.reshape(points, len(names)).T
    voltages = {name: trace for name, trace in zip(names, traces) if name.startswith("v(")}
    if not voltages:
        return result
    output = next(iter(voltages.values()))
    if names[0] == "frequency":
        if "complex" in flags:
            result["ac"] = list(zip(traces[0].real, output))
    elif names[0] == "time":
        result["tran"] = list(zip(traces[0], output))
    elif "complex" not in flags:
        result["dc"] = {name: float(trace[-1]) for name, trace in voltages.items()}
    return result


class UnverifiedBlock(Exception):
    """The block lacks evidence for a SPICE-to-Vult comparison."""


DIODE_DC_LIMIT = 1e-5


def compare_diodes(name, deck, source):
    """Compare DC transfer and a 1 kHz waveform, preserving polarity and offset."""
    tone = np.sin(2 * np.pi * 1000 * np.arange(480) / 48000)
    dc_in, dc_out, audio = diode_traces(deck, tone, 48000)
    actual, kernel_hash = render_filter(source, np.concatenate((dc_in, tone)))
    delta = actual - np.concatenate((dc_out, audio))
    dc_error = float(max(abs(delta[:len(dc_in)])))
    audio_error = float(max(abs(delta[len(dc_in):])))
    limit = DIODE_DC_LIMIT
    return ValidationResult(
        bloco=name, teste="dc_tran", erro_db=None, correlacao=None,
        rmse=float(np.sqrt(np.mean(delta ** 2))), max_diff=max(dc_error, audio_error),
        passou=max(dc_error, audio_error) <= limit,
        detalhes={"model": "diode_network", "temperature_c": 27, "sample_rate_hz": 48000,
                  "stimulus": "IN to OUT, DC sweep and 1 V peak 1 kHz sine, PWL knots at 48 kHz",
                  "dc_points": len(dc_in), "dc_range_v": [-1, 1], "audio_samples": len(tone),
                  "limit_v": limit, "max_dc_error_v": dc_error, "max_audio_error_v": audio_error,
                  "output_range_v": [float(min(audio)), float(max(audio))],
                  "netlist_sha256": digest(deck.encode()), "source_sha256": digest(source.encode()),
                  "kernel_sha256": kernel_hash})


# The 48 kHz trapezoidal model and continuous PWL circuit have different
# integration errors. Bound individual peaks, sustained error and quiet paths.
TRANSIENT_LIMITS = {"peak_error_v": 0.005, "rms_error_v": 0.001, "relative_rms_error": 0.01}


def diode_stimuli():
    """Two independent 48 kHz, zero-state runs including release into silence."""
    rate = 48000
    n = np.arange(480)
    return {
        "sine_burst": np.where(n < 384, np.sin(2 * np.pi * 1000 * n / rate), 0),
        "bipolar_ramp": np.interp(n, [0, 48, 144, 240, 336, 384], [0, 1, 1, -1, -1, 0]),
    }


def transient_metrics(reference, actual, stimulus):
    if reference.shape != actual.shape or not np.isfinite(reference).all():
        raise ValueError("Missing or nonfinite transient reference.")
    reference_rms = float(np.sqrt(np.mean(reference ** 2)))
    if reference_rms < 1e-9:
        raise ValueError("Insufficient probe signal for a relative transient comparison.")
    residual = actual - reference
    rms = float(np.sqrt(np.mean(residual ** 2)))
    metrics = {"peak_error_v": float(np.max(np.abs(residual))),
               "rms_error_v": rms, "relative_rms_error": rms / reference_rms}
    if not all(np.isfinite(v) for v in metrics.values()):
        raise ValueError("Nonfinite transient comparison.")
    return {
        **metrics, "passed": all(metrics[k] <= v for k, v in TRANSIENT_LIMITS.items()),
        "peak_error_sample": int(np.argmax(np.abs(residual))),
        "release_peak_error_v": float(np.max(np.abs(residual[384:]))),
        "reference_rms_v": reference_rms, "output_range_v": [float(reference.min()), float(reference.max())],
        "stimulus_sha256": digest(stimulus.astype("<f8").tobytes()),
    }


def compare_reactive_diodes(name, deck, source):
    """Measure two independent zero-state runs, including release into silence."""
    rate = 48000
    inputs = diode_stimuli()
    runs = {}
    kernel_hash = None
    for label, stimulus in inputs.items():
        _, _, reference = diode_traces(deck, stimulus, rate, sweep=False)
        actual, compiled = render_filter(source, stimulus)
        if kernel_hash is not None and compiled != kernel_hash:
            raise ValueError("Transient runs used different compiled kernels.")
        kernel_hash = compiled
        runs[label] = transient_metrics(reference, actual, stimulus)
    return ValidationResult(
        bloco=name, teste="tran", erro_db=None, correlacao=None,
        rmse=float(np.sqrt(np.mean([r["rms_error_v"] ** 2 for r in runs.values()]))),
        max_diff=max(r["peak_error_v"] for r in runs.values()),
        passou=all(r["passed"] for r in runs.values()),
        detalhes={"model": "diode_network", "temperature_c": 27, "sample_rate_hz": rate,
                  "stimulus": "IN to OUT, zero state per run, 1 V peak PWL at 48 kHz, no alignment or gain fit",
                  "input_reconstruction": "linear_pwl",
                  "reference_origin": "ngspice_same_normalized_netlist",
                  "zoh_validation": "not_run",
                  "samples_per_run": len(inputs["sine_burst"]), "release_start_sample": 384,
                  "limits": TRANSIENT_LIMITS, "runs": runs, "netlist_sha256": digest(deck.encode()),
                  "source_sha256": digest(source.encode()), "kernel_sha256": kernel_hash})


def check_netlist(netlist):
    """Reject simulator directives before normalizing components."""
    lines = [line.strip().lower() for line in netlist.splitlines()
             if line.strip() and not line.lstrip().startswith("*")]
    if lines and lines[-1] == ".end":
        lines.pop()
        if lines and lines[0] == ".netlist":
            lines.pop(0)
    if any(line.startswith(".") for line in lines):
        raise ValueError("Supply one component netlist without SPICE control directives.")


MAX_AC_IMPULSE_SAMPLES = 8 * SAMPLES
AC_IMPULSE_TAIL_WINDOW = 256
AC_IMPULSE_TAIL_LIMIT = 1e-12


def measured_ac_impulse(source):
    """Extend the impulse only as needed; keep the finite tail gate."""
    frames = SAMPLES
    while frames <= MAX_AC_IMPULSE_SAMPLES:
        stimulus = np.zeros(frames)
        stimulus[0] = 1.0
        values, kernel_hash = render_filter(source, stimulus)
        # A single sample can be quiet at a zero crossing while the
        # surrounding response still rings.
        peak = float(np.max(np.abs(values[-AC_IMPULSE_TAIL_WINDOW:])))
        if peak <= AC_IMPULSE_TAIL_LIMIT:
            return values, kernel_hash, peak
        frames *= 2
    raise ValueError(
        f"Vult impulse still has a measurable tail after {MAX_AC_IMPULSE_SAMPLES} frames."
    )


def compare_filter(name, netlist, source=None, sample_rate=48000, *, opamp=None):
    """Compare a trusted local filter_sample module against a normalized component deck."""
    if sample_rate != 48000:
        raise UnverifiedBlock("Studio exports use a fixed 48000 Hz sample rate.")
    try:
        check_netlist(netlist)
        model = analyze_netlist(netlist.encode())
        if opamp is not None:
            from circuit2dsp.passive import passive_source
            generated = passive_source(model["graph"], opamp=opamp)
            if source is None:
                source = generated
        elif source is None:
            source = model["source"]
        if "fun filter_sample(" not in source:
            raise ValueError("A filter_sample module is required.")
        deck = to_netlist(model["graph"])
        if model["kind"] == "diode_network":
            if any(c["kind"] == "c" for c in model["graph"]["components"]):
                return compare_reactive_diodes(name, deck, source)
            return compare_diodes(name, deck, source)
        samples, kernel_hash, tail_peak = measured_ac_impulse(source)
        hz = np.geomspace(20, 20000, 64)
        analog = sample_rate / np.pi * np.tan(np.pi * hz / sample_rate)
        response = ac_responses({name: deck}, analog, opamp=opamp)[name]
        # Bound the temporary transform matrix even for the extended capture.
        times = np.arange(len(samples)) / sample_rate
        measured = np.concatenate([
            np.exp(-2j * np.pi * band[:, None] * times) @ samples
            for band in np.array_split(hz, 8)
        ])
        if not np.isfinite(response).all() or min(np.abs(response)) < 1e-12:
            raise ValueError("No reliable AC reference at one or more frequencies.")
        if min(np.abs(measured)) < 1e-12:
            raise ValueError("No measurable Vult response at one or more frequencies.")
        metrics = errors(measured, response)
        if not all(np.isfinite(value) for value in metrics.values()):
            raise ValueError("Nonfinite comparison.")
    except (ValueError, OSError, RuntimeError, subprocess.SubprocessError) as exc:
        raise UnverifiedBlock(f"Cannot measure a matching Vult response. {exc}") from exc
    return ValidationResult(
        bloco=name, teste="ac", erro_db=metrics["rms_gain_db"], correlacao=None,
        rmse=metrics["rms_gain_db"], max_diff=metrics["max_gain_db"],
        passou=within_implementation_limits(metrics),
        detalhes={"model": "dominant_pole" if opamp else model["kind"],
                  **({"opamp": {**asdict(opamp), "pole_hz": opamp.pole_hz}} if opamp else {}),
                  "sample_rate_hz": sample_rate, "samples": len(samples),
                  "impulse_tail": {"window_samples": AC_IMPULSE_TAIL_WINDOW,
                                   "peak_abs": tail_peak, "limit_abs": AC_IMPULSE_TAIL_LIMIT,
                                   "max_samples": MAX_AC_IMPULSE_SAMPLES},
                  "stimulus": "Unit impulse vs bilinear-mapped AC 1, IN to OUT, zero state, setting 1",
                  "limits": IMPLEMENTATION_LIMITS, "errors": metrics, "netlist_sha256": digest(deck.encode()),
                  "source_sha256": digest(source.encode()), "kernel_sha256": kernel_hash,
                  "points": [{"hz": f, "analog_hz": a, "gain_error_db": 20 * np.log10(abs(v / r)),
                              "phase_error_deg": np.angle(v / r, deg=True)}
                             for f, a, v, r in zip(hz, analog, measured, response)]})


def validate_block(block_name: str, vult_dir: Path, spice_dir: Path,
                   sample_rate: float = 48000.0) -> List[ValidationResult]:
    """Measure the actual paired artifacts, ignoring cached SPICE traces."""
    if Path(block_name).name != block_name:
        raise UnverifiedBlock("Use a local block name.")
    inputs = []
    for directory, suffix in ((vult_dir, ".vult"), (spice_dir, ".cir")):
        candidates = [directory / (name + suffix)
                      for name in dict.fromkeys((block_name, block_name.lower()))]
        existing = [path for path in candidates if path.is_file()]
        if not existing:
            raise UnverifiedBlock(f"Missing {suffix} file for {block_name}")
        path = existing[0]
        try:
            # Case-insensitive filesystems can resolve both names to one file.
            if len(existing) == 2 and not path.samefile(existing[1]):
                raise UnverifiedBlock(f"Ambiguous {suffix} files for {block_name}: "
                                      f"{path.name} and {existing[1].name}. Keep only the intended file.")
            inputs.append(path.read_text())
        except (UnicodeError, OSError) as exc:
            raise UnverifiedBlock(f"Cannot read {path.name}: {exc}") from exc
    return [compare_filter(block_name, inputs[1], inputs[0], sample_rate)]


def main():
    if sys.argv[1:2] == ["--netlist"]:
        import argparse
        parser = argparse.ArgumentParser(description="Check a Studio netlist against ngspice.")
        parser.add_argument("--netlist", type=Path, required=True)
        args = parser.parse_args()
        try:
            result = compare_filter(args.netlist.stem, args.netlist.read_text())
        except (UnverifiedBlock, OSError, UnicodeError) as exc:
            print(json.dumps({"status": "unverified", "reason": str(exc)}))
            return 1
        print(json.dumps({"status": "passed" if result.passou else "failed",
                          "name": result.bloco, "analysis": result.teste, **result.detalhes},
                         indent=2, allow_nan=False))
        return 0 if result.passou else 1

    if len(sys.argv) < 3:
        print("Usage: python validate.py <blocks.json> <vult_dir> [--spice-dir DIR] [--sr RATE]")
        sys.exit(1)

    blocks_path = Path(sys.argv[1])
    vult_dir = Path(sys.argv[2])
    spice_dir = Path("build/spice")
    sample_rate = 48000.0
    
    if "--spice-dir" in sys.argv:
        idx = sys.argv.index("--spice-dir")
        spice_dir = Path(sys.argv[idx + 1])
    
    if "--sr" in sys.argv:
        idx = sys.argv.index("--sr")
        sample_rate = float(sys.argv[idx + 1])

    if not blocks_path.exists():
        print(f"ERROR: File not found: {blocks_path}", file=sys.stderr)
        sys.exit(1)

    print(f"Reading blocks: {blocks_path}")
    with open(blocks_path, 'r', encoding='utf-8') as f:
        blocks_data = json.load(f)

    print(f"Vult directory: {vult_dir}")
    print(f"SPICE directory: {spice_dir}")

    all_results = []
    unverified = []
    for block in blocks_data.get("blocos", []):
        if block["tipo"] == "OUTROS":
            continue
        name = block["nome"]
        try:
            results = validate_block(name, vult_dir, spice_dir, sample_rate)
            if not results:
                raise UnverifiedBlock("No comparisons were performed.")
        except UnverifiedBlock as error:
            unverified.append({"block": name, "reason": str(error)})
            print(f"UNVERIFIED {name}: {error}", file=sys.stderr)
        else:
            all_results.extend(results)

    if not all_results and not unverified:
        print("UNVERIFIED: No eligible blocks.", file=sys.stderr)

    failed = sum(1 for result in all_results if not result.passou)
    passed = len(all_results) - failed
    status = "failed" if failed else "passed"
    if not failed and (unverified or not all_results):
        status = "unverified"
    report = {
        "status": status,
        "unverified": unverified,
        "resultados": [asdict(result) for result in all_results],
        "resumo": {
            "total": len(all_results),
            "passaram": passed,
            "falharam": failed,
        },
    }
    vult_dir.mkdir(parents=True, exist_ok=True)
    report_path = vult_dir / "validation_report.json"
    with tempfile.NamedTemporaryFile("w", dir=vult_dir, delete=False) as output:
        json.dump(report, output, indent=2, allow_nan=False)
    os.replace(output.name, report_path)
    print(f"Validation {status}. Report written to {report_path}")
    return 0 if status == "passed" else 1


if __name__ == "__main__":
    sys.exit(main())
