# One circuit graph, two DSP exports

[Try the CLI](build.md#automatic-conversion) · [Recognition study](reader-study.md) · [Solver study](solver-study.md) · [Verification](validation.md)

## Decision

Keep the [Circuit2DSP graph](../circuit2dsp/circuit_graph.py) as the shared representation. Reuse one intake, correction and verification path. Add small adapters where a second implementation can expose an error or produce a useful artifact. Keep tools with heavy runtimes, model downloads or incompatible distribution terms outside the hosted service.

**Vult** is a DSP language and compiler. It expresses a filter or circuit model as a sample processing function that can be compiled for different targets. **Wave digital filters (WDF)** are a method for simulating electrical ports with incident and reflected waves. A WDF could itself be written in Vult. The second export here is a standalone C++17 implementation. A `.wdf` file is specific to a description language such as Chowdhury's compiler.

## Circuit2WDF in practice

Run in the [development environment](build.md) with a C++17 compiler available as `c++`. The following uses a PDF and an independently supplied check on its connections.

```sh
python circuit2vult/circuit2vult.py examples/vector_rc.pdf \
  --reference examples/rc_low_pass.cir --wdf --out build/checked-rc
python circuit2vult/circuit2vult.py examples/bridge_rc.cir --wdf --out build/checked-bridge
python scripts/compare_wdf.py --html build/filters.html > build/wdf.json
```

The [converter](../circuit2vult/automatic.py) checks the graph, runs the existing Vult comparison, then builds and measures the exact C++ header in a temporary directory. A passing bundle contains `circuit.cir`, `Circuit.vult`, `CircuitWdf.h` and `report.json`. Read `wdf.processor` for its C++ type. A failed, unsupported or unverified request returns nonzero and publishes no partial bundle. Omit `--wdf` for a Vult-only export. The batch report marks unsupported cases separately. A failed measurement or no passing case fails the batch.

Open `build/filters.html` locally to compare the measured native and oversampled gain, gain error and phase error against nominal ngspice. Select a filter and move the slider or use the arrow keys. The page embeds only verified sweeps, makes no network requests and requires a new output path. The same data is in each passing report under `sweep`.

Include the header in the consumer. This example uses the processor type generated from [loaded_rc.cir](../examples/loaded_rc.cir). Use the type printed for your circuit. Two different decks have distinct namespaces so both can be included in one program.

```cpp
#include "CircuitWdf.h"

using Filter = circuit2dsp::wdf_d6d25eb1597a471c::Circuit<48000>;
struct Stereo {
    Filter left, right;
    void process(double& l, double& r) {
        l = left.processSample(l);
        r = right.processSample(r);
    }
    void reset() { left.reset(); right.reset(); }
};
```

Keep each instance alive across blocks. Use the actual processing rate, one of 48000, 96000, 192000 or 384000 Hz. A higher-rate instance needs higher-rate input. For automatic resampling at a 48 kHz host rate, select the separate [oversampled processor](#oversampling-at-48-khz). The measured loaded RC filter stores two doubles, 16 bytes per channel on Linux x86-64 with GCC 14.2. The generated sample function has no external dependency, allocation, I/O or runtime matrix solve. This size excludes code, host buffers and build tools. Studio uses its existing playback engines. Neither the server nor the browser compiles C++.

## How a circuit selects a model

1. [Read and audit](reader-study.md) component identities, literal values, units, ordered pins, nets, models and source locations. Keep IN, OUT and ground fixed. Unresolved pins, unknown models or conflicting independent references stop automatic export. A scan requires an independent reference.
2. [Reduce a fixed RLC network](../circuit2dsp/wdf.py) by combining parallel edges and degree-two internal nodes. Compute the port resistances as R, 1/(2 fₛ C) and 2 fₛ L. Accumulate reflected waves, scatter the source wave back down the tree, then update the reactive memories. A grounded leaf provides the OUT probe.
3. If a bridge remains or the tree loses the probe, use a linear multiport. With internal incidence B and diagonal port conductance G, solve the nodal system with matrix B G Bᵀ once per rate. Emit only the state and OUT rows. Reconstruct incident waves as twice the branch voltage minus the reflected wave. Reject ill-conditioned models. The [tests](../tests/test_wdf.py) include a reversed bridge, a probe without a grounded leaf, a changed resistor, and failed comparison controls.
4. Keep variable resistors, ideal amplifiers and nonlinear devices on their existing supported paths. A WDF request for these models is explicitly unsupported. The [two-port experiment](solver-study.md#two-port-experiment) tests a possible future nonlinear solver separately.

## Results and limits

Baseline [2c4bdcc](https://github.com/mdmarinato/circuit2dsp/tree/2c4bdccc3f5359c17f076722f7cd31321f744440/examples) contains 16 text examples. All 16 passed the Vult gate. Nine also passed native WDF. Eight reduce to trees (both first-order RC filters, loaded RC and RL, parallel resonator and three series RLC probes). The RC bridge uses the multiport. Five diode cases, Sallen-Key and variable RC remained outside WDF. These counts describe one regression set.

The [measurement code](../circuit2vult/wdf.py) starts from rest, resets after a nonzero input and checks a second silent channel. Compare a unit impulse at OUT, 8192 samples at 48 kHz and proportionally longer traces at 96, 192 and 384 kHz. Compare 64 logarithmic frequencies from 20 Hz to 20 kHz against ngspice AC 1 at both the original frequency and the bilinear mapping fₛ tan(π f/fₛ)/π. The maximum permitted mapped errors are 0.001 dB and 0.01°. The 48 kHz sample limit against compiled Vult is 10⁻⁹. No delay or gain fitting is applied.

| WDF rate | Largest mapped gain / phase error | Largest original-frequency gain / phase error | Largest absolute complex response difference at original frequencies |
| --- | --- | --- | --- |
| 48 kHz | 8.98 × 10⁻⁹ dB / 4.63 × 10⁻⁸° | 18.25 dB / 21.99° | 0.2671 |
| 96 kHz | 9.28 × 10⁻⁹ dB / 5.48 × 10⁻⁸° | 2.78 dB / 4.24° | 0.0550 |
| 192 kHz | 7.48 × 10⁻⁹ dB / 5.30 × 10⁻⁸° | 0.64 dB / 1.00° | 0.0139 |
| 384 kHz | 1.05 × 10⁻⁸ dB / 4.57 × 10⁻⁸° | 0.157 dB / 0.246° | 0.00350 |

Each column takes its own maximum over nine circuits. **The two 48 kHz implementations agreed within 1.46 × 10⁻¹¹ per sample.** Both can still depart from the analog curve near Nyquist. The largest original-frequency dB gap was in the series RLC low-pass stopband. The absolute complex difference helps interpret relative errors near silence. Higher native rates reduced the gap on these inputs. The native rows use no sample rate conversion.

### Oversampling at 48 kHz

Use the type in `wdf.oversampled_48k.processor` for a 48 kHz stream. The loaded RC example uses this type.

```cpp
using HighRate = circuit2dsp::wdf_d6d25eb1597a471c::Oversampled48;
static_assert(HighRate::latencyFrames == 64);
HighRate left, right;
```

Call `processSample` once per host frame per channel. Each processor interpolates by eight, runs the same circuit at 384 kHz and decimates by eight. Both filters use 513 symmetric taps, a 24 kHz cutoff and a Kaiser window with β = 11. Each adds 32 host frames. Delay a parallel dry path by 64 frames (1.33 ms) and reset both paths together. The native processor remains available for minimum latency.

At 64 frequencies across the same nine filters the largest deviations from **nominal** ngspice were **0.157 dB, 0.246° and 0.00350** absolute complex difference after removing only the declared delay. The largest native 48 kHz gain deviation of 18.25 dB occurs in a stopband. These maxima describe the test set and do not predict an audible improvement of that magnitude. Against the **mapped 384 kHz** target, the full path stayed within 0.000033 dB and 0.000001°. Export requires the existing mapped limits across all paths. The [regression](../tests/test_wdf.py) also compares direct convolution and rejects a one-frame timing error.

The filter design was checked offline against [SciPy firwin](https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.firwin.html) and its [polyphase filtering convention](https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.upfirdn.html). In SciPy 1.17 the largest coefficient difference was below 10⁻¹⁷. Neither SciPy nor a resampling library is needed at runtime. Measure CPU headroom on the target before live use. Hardware equivalence and listening preference remain untested.

### Optional third implementation

The comparison uses the same reduced tree with different scattering code. A misread drawing or shared tree error can fool both. Download the pinned single header locally. The adapter checks its SHA-256 before compilation and compares all four native rates with the same 10⁻⁹ peak limit. Only trees support this extra check. The measured maximum over eight trees was 2.11 × 10⁻¹⁵. The header stays outside the export.

```sh
mkdir -p build
curl -fsSL https://raw.githubusercontent.com/Chowdhury-DSP/chowdsp_wdf/3c9265b73f441f79f66cd7f9e3625f56c0e99881/single_include/chowdsp_wdf/chowdsp_wdf.h -o build/chowdsp_wdf.h
python scripts/compare_wdf.py --header build/chowdsp_wdf.h > build/wdf-reference.json
CHOWDSP_WDF_HEADER=build/chowdsp_wdf.h python -m unittest discover -s tests -p test_wdf.py
```

For a single tree, `--wdf-header build/chowdsp_wdf.h` on the automatic CLI requests the extra comparison and implies `--wdf`.

### Time the generated code

The [local benchmark](../scripts/benchmark_wdf.cpp) sends a 997 Hz sine to two independent channels at 48 kHz, with half amplitude on the right. It warms up for 32 blocks, then measures 2,000 stereo blocks of 128 frames. The checksum consumes the output. Different delays change the checksum.

```sh
python circuit2vult/circuit2vult.py examples/series_rlc.cir --wdf --out build/timed
ns=$(python -c 'import json; print(json.load(open("build/timed/report.json"))["wdf"]["processor"].rsplit("::", 1)[0])')
c++ -std=c++17 -O3 -Ibuild/timed -DWDF_NAMESPACE="$ns" scripts/benchmark_wdf.cpp -o build/bench
build/bench
```

The oversampled path groups both passes by polyphase index, skips known zero taps and reads prior frames before advancing the circuit. Three alternating runs on a shared x86-64 Linux host with GCC 14.2 gave median block times of 206–236 µs for [the original loops](https://github.com/mdmarinato/circuit2dsp/tree/7715c9b) and 89–98 µs for the grouped loops. The largest grouped block took 3.15 ms, longer than the 2.67 ms audio deadline. These are wall-clock observations including scheduler interference. Keep the native path available and retest under realistic load on the intended device.
