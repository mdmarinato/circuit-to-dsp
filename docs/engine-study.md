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

## Selection across 21 repositories

The baseline is Circuit2DSP. The [reader study](reader-study.md#what-to-integrate) covers SchematicNetlist, Sketch-to-Circuit, SINA, CircuitSense and schematic-to-spice. The remaining projects are below. BYOD and Build Your Own Distortion are one project. ChowCentaur is part of KlonCentaur. Each link pins the inspected revision. Terms describe the reviewed files, not every dependency, model, dataset or asset.

| Project | Terms observed | Integration decision |
| --- | --- | --- |
| [circuit2dsp](https://github.com/mdmarinato/circuit2dsp/tree/2c4bdccc3f5359c17f076722f7cd31321f744440) | MIT | Keep the versioned graph, independent reference check, fail-closed exports and Studio listening path. The normalized deck is the boundary between readers and solvers. |
| [vult](https://github.com/vult-dsp/vult/tree/cc56038e06ae4745b17bcd7e611e7b21d87ea51c) | MIT code, graphics excluded | Retain the existing npm 0.4.15 toolchain for executable Vult comparisons. The source snapshot is for review. |
| [chowdsp_wdf](https://github.com/Chowdhury-DSP/chowdsp_wdf/tree/3c9265b73f441f79f66cd7f9e3625f56c0e99881) | BSD-3-Clause, additional MIT notice in the single header | Use as an optional compiled comparator. Compare polarity at every reduction and channel isolation. Keep user exports standalone. |
| [wdf_compiler](https://github.com/Chowdhury-DSP/wdf_compiler/tree/f2820fed5ca96e8e06886038604f3c721ff6e95f) | MIT | Study SPQR decomposition and multi-language emitters. Source builds require Jai. The [inspected release](https://github.com/Chowdhury-DSP/wdf_compiler/releases/tag/v1.1.0) has no Linux binary. Revisit DSL output after checking custom roots, units and rigid code generation. |
| [LiveWDF](https://github.com/Yahiake/LiveWDF/tree/2d36e12faab578f2b627320ea3636a301e68f176) | AGPLv3 | Separate rate-independent topology from runtime convergence and partitioning. Use latch transitions as an event-timing stress case. Keep implementation independent. |
| [pedalkernel](https://github.com/ajmwagar/pedalkernel/tree/6981257e22bd6ac98a3920ded703036fbff5aff6) | [AGPLv3-or-later notice with additional hardware condition](https://github.com/ajmwagar/pedalkernel/blob/6981257e22bd6ac98a3920ded703036fbff5aff6/LICENSE) | Study circuit provenance, DC bias, SPQR and model limits. Preserve source and load when joining stages. Review the extra terms before considering reuse. |
| [rt-wdf_lib](https://github.com/RT-WDF/rt-wdf_lib/tree/4d250f1fc1ad4adaf09d82ce353443174ce2ddd7) | [Source header](https://github.com/RT-WDF/rt-wdf_lib/blob/4d250f1fc1ad4adaf09d82ce353443174ce2ddd7/Libs/rt-wdf/rt-wdf.h) offers GPLv2+ or AGPLv3 | Use the published multiport method as a reference. Avoid adding Armadillo or a second runtime for a fixed precomputed solve. |
| [LiveSPICE](https://github.com/dsharlet/LiveSPICE/tree/b2a4bb0ec4d3c4cdb158530ab4b20c13207030f7) | MIT | Its C# simulation exposes oversampling, iteration limits and divergence. Compare those diagnostics in offline tests before considering a .NET dependency. Keep ngspice as the current electrical reference. |
| [Cathodyne](https://github.com/mmsaudio/Cathodyne/tree/410e5592878ec7dce0b0675e8dee34de4734c62a) | GPLv3 | Study interactive tube-stage controls and operating point displays. A triode model still needs pin roles, bias, load and validated curves. Keep JUCE outside Studio. |
| [differentiable-wdfs](https://github.com/jatinchowdhury18/differentiable-wdfs/tree/07a4a33fec8e73f7156c7840f5f86111160adb8d) | BSD-3-Clause | Consider TensorFlow parameter calibration offline only after component identity and connectivity are established. Fit bounded parameters on one capture and test another. Preserve nominal values. |
| [WaveDigitalFilters](https://github.com/jatinchowdhury18/WaveDigitalFilters/tree/f391774967fa29aa595de6b594077167a9502765) | GPLv3 | Use the prototyper and clipper examples to design independent port-order and diode-polarity tests. Avoid redistributing example plugins. |
| [KlonCentaur](https://github.com/jatinchowdhury18/KlonCentaur/tree/f3bb633a593b6fbb22a44c1ef9d1dbedbfe92d5b) | BSD-3-Clause | Compare physical and learned gain stages at multiple drive levels. Preserve the feed-forward path. Treat neural replacements as fitted models and check weights separately. |
| [Sfaser25](https://github.com/claudioeutizi/Sfaser25/tree/075ef7457406246255b8be1af572b2d876aeec40) | MIT | A useful moving JFET resistance and all-pass test. Compare notch motion and phase against independent SPICE before adding modulation. |
| [Tommy](https://github.com/tehguitarist/Tommy/tree/9fc9688da9501819260455f17e72bbc40496b2ff) | AGPLv3 | Study preparing oversampling variants off the audio thread. Test alias spectra and latency across transitions. |
| [BYOD](https://github.com/Chowdhury-DSP/BYOD/tree/1cf22b6ac802b9dc33cfc9f8dd6af5b3c3e40bc9) | [GPLv3 and separate iOS arrangement](https://github.com/Chowdhury-DSP/BYOD/blob/1cf22b6ac802b9dc33cfc9f8dd6af5b3c3e40bc9/docs/Licensing.md) | Use the chain, metering and state recall as interaction references. A chain of digital effects cannot prove analog interstage loading. |
| [ChowKick](https://github.com/Chowdhury-DSP/ChowKick/tree/4a11869c961f1580b6cf5e8be2eb3aebdb42b1d2) | BSD-3-Clause | Use pulse plus resonance as a stress stimulus for the existing drum and A/B paths. Keep instrument generation separate from the circuit under test. |

## From numerical agreement to a hardware claim

- **Recognition** needs independent designs and incorrect controls. Score missed parts, wrong units, pin roles, net merges, false accepts and abstentions separately. See [additional datasets and tools](reader-study.md#next-experiment-on-independent-data).
- **Electrical behavior** needs bias, frequency response, phase and transient traces at named probes. The [solver study](solver-study.md#additional-candidates) evaluates five additional implementation options. Test component tolerances, source/load changes, startup and sustained clipping before promoting a device family.
- **Audio** needs a common, unprocessed input, isolated state per channel and route, and explicit sample rate, control schedule, gain and latency. Keep a dry reference. Compare output nulls and aliasing before level-matched listening. Measure maximum block time and overruns on the target machine.
- **Hardware** needs calibrated volts per digital unit, loopback delay and noise floor. Consider [pyfar](https://github.com/pyfar/pyfar/tree/6c449aa7f3d6875a3a810c11ffc8c1f597b188ea) (MIT) for deconvolution and [syncsweptsine](https://github.com/SiggiGue/syncsweptsine/blob/3df8f372c3b3d716f80e40f3d786bc8c39dcd1c0/syncsweptsine.py) (MPL-2.0) for [synchronized harmonic sweeps](https://ant-novak.com/pages/sss/). Restrict each harmonic to frequencies below Nyquist. Complement sweeps with two-tone intermodulation and release tests. Preserve raw timing and absolute gain.
- **Delivery** needs format and host validation. Consider [clap-validator](https://github.com/free-audio/clap-validator/tree/1ca4c22f3214089d8c422a8df096d977adfe7ce7) (MIT) and external [pluginval](https://github.com/Tracktion/pluginval/tree/0b11c6697c776354fcd1fddf356d9e75056276dd) (GPLv3) alongside the current [plugin tests](plugins.md). These four additional audio tools were reviewed only.

## Reusable development brief

> Extend Circuit2DSP one independently testable circuit family at a time. Start with a real schematic, a separately checked netlist and a deliberately damaged variant. Preserve the original values, pin evidence, model identities, controls, source and load in the common graph. Explain ambiguities and block unsafe conversions. Choose a solver by topology and device physics, then compare the exact exported artifact with a second implementation and an electrical reference under identical conditions. Report both discretization and implementation errors, unsupported cases, resource cost and the smallest failing input. Keep hosted work bounded and move native builds and training offline. Reuse compatible code with notices and document external references. Add listening and plugin support after validation. Reserve physical fidelity claims for calibrated captures. Commit tests, evidence and remaining limits in a focused PR that another session can resume.
