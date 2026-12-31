"""Actual compiled native binary32 host, not a product plugin or DAW."""
from contextlib import contextmanager
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

import numpy as np

from scripts import check_nominal_rate_fidelity as rates
from scripts import check_oversampled_host_fidelity as direct
from scripts import check_polyphase_host_fidelity as poly
from scripts.check_mna_reduction import NATIVE_WAVEFORM_V


ROOT = Path(__file__).resolve().parents[1]
COMPILER = ROOT / "node_modules/.bin/vultc"
SPOTS = rates.SPOTS + (
    ("rc", "C", 96000, "ordinary"),
    ("rc", "R", 96000, "ordinary"),
    ("higher_q_rlc", "L", 96000, "prewarp"),
)


def digest(data):
    return sha256(data).hexdigest()


def host_source(factor):
    kernel = direct.taps(factor)
    # 17 digits plus suffix make each native FIR literal an explicit float32.
    literals = ",\n".join(format(float(x), ".16e") + "f" for x in kernel)
    return f"""#include <array>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <limits>
#include "circuit.h"
static_assert(std::numeric_limits<float>::is_iec559 &&
              std::numeric_limits<float>::digits == 24, "Expected binary32");
constexpr int L = {factor};
constexpr int H = {len(kernel)};
constexpr float taps[H] = {{{literals}}};
struct Host {{
  Circuit__ctx_type_0 ctx{{}};
  std::array<float,65> xhist{{}};
  std::array<float,H> yhist{{}};
  int xi=0, yi=0;
  float process(float x, bool wire) {{
    if constexpr (L==1) return wire ? x : Circuit_filter_sample(ctx,x,1.f);
    xhist[xi]=x;
    float out=0.f;
    for(int p=0;p<L;++p){{
      float interp=0.f;
      int j=xi;
      for(int k=p;k<H;k+=L){{
        interp += (taps[k]*static_cast<float>(L))*xhist[j];
        j=(j+64)%65;
      }}
      float y=wire ? interp : Circuit_filter_sample(ctx,interp,1.f);
      yhist[yi]=y;
      if(p==0){{
        int v=yi;
        for(int k=0;k<H;++k){{
          out += taps[k]*yhist[v];
          v=(v+H-1)%H;
        }}
      }}
      yi=(yi+1)%H;
    }}
    xi=(xi+1)%65;
    return out;
  }}
}};
int main(int argc,char**argv){{
  const bool wire=argc==2 && std::strcmp(argv[1],"--wire")==0;
  if(argc>1 && !wire)return 2;
  Host host{{}};
  char token[128];
  while(std::scanf("%127s",token)==1){{
    if(std::strcmp(token,"|")==0)continue;
    if(std::strcmp(token,"!")==0){{host=Host{{}};continue;}}
    char* end=nullptr;
    float x=std::strtof(token,&end);
    if(end==token || *end || !std::isfinite(x))return 3;
    float y=host.process(x,wire);
    if(!std::isfinite(y))return 4;
    std::printf("%.10g\\n",y);
  }}
  return 0;
}}
"""


@contextmanager
def native_executable(source, rate, *, harness=None):
    if rate not in rates.RATES:
        raise ValueError("Unknown internal rate.")
    factor = rate // direct.BASE_RATE
    compiler = shutil.which("c++")
    if not compiler or not COMPILER.is_file():
        raise ValueError("Native compiler and pinned Vult required.")
    harness = host_source(factor) if harness is None else harness
    with TemporaryDirectory(prefix="c2d-native-host-") as tmp:
        folder = Path(tmp)
        (folder / "Circuit.vult").write_text(source)
        subprocess.run([str(COMPILER), "-samplerate", str(rate), "-ccode",
                        "-o", "circuit", "Circuit.vult"], cwd=folder, check=True,
                       capture_output=True, timeout=30)
        (folder / "host.cpp").write_text(harness)
        subprocess.run([compiler, "-O2", "-std=c++17", "-ffp-contract=off",
                        "-I", str(ROOT / "plugins"), "circuit.cpp", "host.cpp", "-o", "host"],
                       cwd=folder, check=True, capture_output=True, timeout=30)
        identity = {"source_sha256": digest(source.encode()),
                    "generated_cpp_sha256": digest((folder / "circuit.cpp").read_bytes()),
                    "generated_header_sha256": digest((folder / "circuit.h").read_bytes()),
                    "harness_sha256": digest(harness.encode()),
                    "compiler": subprocess.check_output([compiler, "--version"], text=True).splitlines()[0]}
        yield folder / "host", identity


def native_render(exe, values, blocks=None, *, reset=False, wire=False, kernel_only=False):
    values = poly.finite_vector(values)
    if len(values) > 65536:
        raise ValueError("Bounded input required.")
    sizes = direct.checked_blocks(len(values), blocks)
    tokens = []
    offset = 0
    for length in sizes:
        tokens.append("!" if reset else "|")
        tokens.extend(format(v, ".17g") for v in values[offset:offset + length])
        offset += length
    if wire and kernel_only:
        raise ValueError("Select one native diagnostic mode.")
    cmd = [str(exe)] + (["--wire"] if wire else ["--kernel-only"] if kernel_only else [])
    result = subprocess.run(cmd, input="\n".join(tokens) + "\n", text=True, capture_output=True, timeout=30)
    if result.returncode != 0:
        raise ValueError("Native host returned nonzero " + str(result.returncode))
    trace = np.asarray([float(x) for x in result.stdout.splitlines()], dtype=float)
    if trace.shape != values.shape or not np.isfinite(trace).all():
        raise ValueError("Missing/nonfinite actual native samples.")
    return trace


def js_render(source, values, factor):
    high_in = poly.interpolate(values, factor)
    high, compiler_hash = rates.render_filter(source, high_in)
    return poly.decimate(high, factor), compiler_hash


def floor_metrics(js, native):
    nearest = js.astype(np.float32).astype(float)
    return {"native_vs_js_peak": poly.peak(native, js),
            "nearest_f32_vs_js_peak": poly.peak(nearest, js),
            "native_vs_nearest_f32_peak": poly.peak(native, nearest),
            "nearest_above_limit": int(np.count_nonzero(abs(nearest-js) > NATIVE_WAVEFORM_V)),
            "native_above_limit": int(np.count_nonzero(abs(native-js) > NATIVE_WAVEFORM_V)),
            "js_sha256": direct.trace_hash(js), "native_sha256": direct.trace_hash(native)}


def attempt(case, output, rate, mode, frequencies, reference, ratio, *, executable=native_executable):
    if ratio > 1.:
        raise ValueError("Incomplete nominal reference.")
    source = rates.diagnostic_source(case, output, rate, mode)
    factor = rate // direct.BASE_RATE
    impulse = np.zeros(direct.IMPULSE_SAMPLES)
    impulse[0] = 1.
    nonimpulse = direct.series_nonimpulse_stimulus()
    impulse_js, compiler_js = js_render(source, impulse, factor)
    nonimpulse_js, compiler_nonimpulse = js_render(source, nonimpulse, factor)
    if compiler_js != compiler_nonimpulse:
        raise ValueError("Compiled JS identity changed.")
    with executable(source, rate) as (exe, identity):
        n_impulse = native_render(exe, impulse)
        n_nonimpulse = native_render(exe, nonimpulse)
    impulse_metrics = floor_metrics(impulse_js, n_impulse)
    nonimpulse_metrics = floor_metrics(nonimpulse_js, n_nonimpulse)
    theoretical = direct.multirate_theory(case, output, frequencies, factor, mode)
    js_dft = direct.dtft(impulse_js, frequencies, direct.BASE_RATE)
    n_dft = direct.dtft(n_impulse, frequencies, direct.BASE_RATE)
    e_js = rates.errors(js_dft, theoretical)
    e_native = rates.errors(n_dft, theoretical)
    if not all(math_value == math_value and np.isfinite(math_value)
               for math_value in (*e_js.values(), *e_native.values())):
        raise ValueError("Nonfinite native or JS frequency comparison.")
    t_js = float(np.max(abs(impulse_js[-256:])))
    t_native = float(np.max(abs(n_impulse[-256:])))
    js_ok = t_js <= direct.TAIL_LIMIT and rates.within_implementation_limits(e_js)
    native_ok = t_native <= direct.TAIL_LIMIT and rates.within_implementation_limits(e_native)
    wave_ok = max(impulse_metrics["native_vs_js_peak"],
                  nonimpulse_metrics["native_vs_js_peak"]) <= NATIVE_WAVEFORM_V
    aligned = rates.nominal_metrics(frequencies, n_dft * direct.alignment(frequencies, factor), reference)
    return {"status": "measured", "qualification": "qualified" if js_ok and native_ok and wave_ok else "refused",
            "js_implementation_ok": bool(js_ok), "native_implementation_ok": bool(native_ok),
            "native_waveform_ok": bool(wave_ok), "identity": identity, "js_compiler_sha256": compiler_js,
            "impulse_stimulus_sha256": direct.trace_hash(impulse),
            "nonimpulse_stimulus_sha256": direct.trace_hash(nonimpulse),
            "impulse": impulse_metrics, "nonimpulse": nonimpulse_metrics,
            "js_errors": e_js, "native_errors": e_native, "js_tail": t_js, "native_tail": t_native,
            "aligned_nominal_metrics": aligned,
            "meets_nominal_target": aligned["max_gain_db"] <= rates.BAND_LIMIT[0] and
                                    aligned["max_phase_deg"] <= rates.BAND_LIMIT[1]}


def wire_witness(case, factor, *, executable=native_executable):
    impulse = np.zeros(direct.IMPULSE_SAMPLES)
    impulse[0] = 1.
    source = rates.diagnostic_source(case, "C", direct.BASE_RATE * factor, "ordinary")
    with executable(source, direct.BASE_RATE * factor) as (exe, identity):
        wire = native_render(exe, impulse, wire=True)
    previous = poly.decimate(poly.interpolate(impulse, factor), factor)
    f = np.linspace(20., 20000., 1025)
    aligned = direct.dtft(wire, f, direct.BASE_RATE) * direct.alignment(f, factor)
    e = rates.errors(aligned, np.ones(len(f)))
    index = int(np.argmax(abs(wire)))
    okay = (index == direct.DELAY and e["max_gain_db"] <= direct.WIRE_GAIN_DB
            and e["max_phase_deg"] <= direct.WIRE_PHASE_DEG)
    return {"factor": factor, "status": "measured" if okay else "incomplete", "identity": identity,
            "wire_peak_index": index, "wire_errors": e,
            "prior_js_wire_difference": poly.peak(wire, previous), "wire_sha256": direct.trace_hash(wire)}


def state_witness(case, output, factor, mode, *, executable=native_executable, source_function=rates.diagnostic_source):
    source = source_function(case, output, factor * direct.BASE_RATE, mode)
    values = direct.series_nonimpulse_stimulus()
    blocks = direct.partition(len(values))
    with executable(source, factor * direct.BASE_RATE) as (exe, identity):
        whole = native_render(exe, values)
        block = native_render(exe, values, blocks)
        fresh = native_render(exe, values)
        negative = native_render(exe, values, blocks, reset=True)
    okay = np.array_equal(whole, block) and np.array_equal(whole, fresh) and poly.peak(whole, negative) > 1e-6
    return {"status": "measured" if okay else "incomplete", "identity": identity,
            "block_count": len(blocks), "same_partition": bool(np.array_equal(whole, block)),
            "fresh_reset": bool(np.array_equal(whole, fresh)), "negative_difference": poly.peak(whole, negative),
            "whole_sha256": direct.trace_hash(whole), "blocked_sha256": direct.trace_hash(block)}


def run():
    nominal = {case.family: case for case in rates.population() if case.draw == 0}
    refs = {}
    for case in nominal.values():
        try:
            refs[case.family] = direct.nominal_reference(case)
        except (ValueError, RuntimeError, OSError, subprocess.SubprocessError) as exc:
            refs[case.family] = str(exc)
    rows = []
    for name, output, rate, mode in SPOTS:
        row = {"family": name, "output": output, "rate": rate, "mode": mode}
        try:
            reference = refs[name]
            if isinstance(reference, str):
                raise ValueError(reference)
            f, measured, ratios = reference
            row.update(attempt(nominal[name], output, rate, mode, f, measured[output], ratios[output]))
        except (ValueError, RuntimeError, OSError, subprocess.SubprocessError) as exc:
            row.update(status="blocked", reason=str(exc))
        rows.append(row)
    wire = []
    for factor in poly.FACTORS:
        try:
            wire.append(wire_witness(nominal["rc"], factor))
        except (ValueError, RuntimeError, OSError, subprocess.SubprocessError) as exc:
            wire.append({"factor": factor, "status": "blocked", "reason": str(exc)})
    state = []
    for name, output, factor, mode in direct.STATE_SPOTS:
        row = {"family": name, "output": output, "factor": factor, "mode": mode}
        try:
            row.update(state_witness(nominal[name], output, factor, mode))
        except (ValueError, RuntimeError, OSError, subprocess.SubprocessError) as exc:
            row.update(status="blocked", reason=str(exc))
        state.append(row)
    complete = all(r["status"] == "measured" for r in (*rows, *wire, *state))
    return {"scope": "actual native binary32 offline host, no plugin/DAW or product change",
            "status": "measured" if complete else "incomplete", "population": len(rows),
            "qualified": sum(r.get("qualification") == "qualified" for r in rows),
            "refused": sum(r.get("qualification") == "refused" for r in rows),
            "native_waveform_limit": NATIVE_WAVEFORM_V, "frequency_limits": rates.IMPLEMENTATION_LIMITS,
            "cases": rows, "wire": wire, "state": state}


def main():
    report = run()
    print(json.dumps(report, indent=2, allow_nan=False))
    raise SystemExit(0 if report["status"] == "measured" else 1)


if __name__ == "__main__":
    main()
