# Beyond series and parallel circuits

[Validation](validation.md#reactive-diode-comparison) · [Build](build.md) · [Roadmap](roadmap.md)

**Use two distinct benchmarks.** The passive [RC bridge](../examples/bridge_rc.cir) tests whether the compiler can represent a rigid interconnection. The [diode ladder with a bridge capacitor](https://github.com/mdmarinato/circuit2dsp/blob/1aad82a5564fc3c2652a72cc6fdaf1b10cd08fa6/examples/diode_bridge_ladder.cir) tests two coupled nonlinear ports. A capacitor across a resistor alone makes a parallel branch. These circuits expose different failure modes.

## Compiler decisions

1. Preserve the input graph, including probe polarity and the mapping from each physical pin to each internal port. Collapse series and parallel sections. For a remaining rigid section derive a scattering matrix from modified nodal analysis (MNA). Include source impedance, loads and feedback. Recompute it when the sample rate or a relevant value changes. Check each port against a nodal solve before benchmarking audio. See [Werner, sections 2.2–2.4](https://stacks.stanford.edu/file/druid:jy057cz8322/KurtJamesWernerDissertation-augmented.pdf) and [Chowdhury, section 3.4](https://arxiv.org/pdf/2210.12554).
2. For multiple interacting nonlinearities, eliminate the linear unknowns once per fixed configuration and solve the coupled residual at each sample. Use the previous solution as the starting point and commit reactive history only on convergence. Report iteration exhaustion and nonfinite samples as failures. Independently cascading clippers loses loading through the bridge. See [Werner et al., DAFx 2015](https://ccrma.stanford.edu/~jingjiez/portfolio/gtr-amp-sim/pdfs/Resolving%20Wave%20Digital%20Filters%20with%20MultipleMultiport%20Nonlinearities.pdf).
3. Keep the specialized two-shunt Vult solve as a comparator. Newton is a candidate for extending coverage. The test below gives no evidence of a speed advantage. Measure worst block time, iteration counts and alias spectra under automation before enabling live processing.

Two upstream details matter here. [wdf_compiler](https://github.com/Chowdhury-DSP/wdf_compiler/blob/f2820fed5ca96e8e06886038604f3c721ff6e95f/compiler/modules/netlist_converter.jai#L210-L244) restricts native diode handling to one pair of nodes. Its [standalone converter](https://github.com/Chowdhury-DSP/wdf_compiler/blob/f2820fed5ca96e8e06886038604f3c721ff6e95f/compiler/netlist_converter_standalone.jai#L45-L65) can solve rigid scattering but flags the handoff to code generation as unfinished. [LiveWDF](https://github.com/Yahiake/LiveWDF/blob/2d36e12faab578f2b627320ea3636a301e68f176/src/compiler/TopologyPlan.h) separates topology from the rate-dependent solve partition. [RT-WDF](https://github.com/RT-WDF/rt-wdf_lib/blob/4d250f1fc1ad4adaf09d82ce353443174ce2ddd7/Libs/rt-wdf/rt-wdf_nlSolvers.cpp#L116-L160) illustrates a capped Newton loop. [PedalKernel](https://github.com/ajmwagar/pedalkernel/blob/6981257e22bd6ac98a3920ded703036fbff5aff6/docs/modeling-limits.md) documents approximations including interstage loading and op-amp limits. Preserve these distinctions in model reports.

## Additional candidates

These source inspections informed the design. None of the following packages ran in the experiment.

| Pinned source | Decision and constraints |
| --- | --- |
| [breadboard-lv2](https://github.com/arenyart/breadboard-lv2/blob/659f1ae781e1a9a7afff039e49292e485d9b6c0d/src/circuit/mna_solver.cpp#L1643-L1725) · MIT | Study its Schur reduction and cached versus fresh Jacobian solves. Benchmark a fresh solve first to detect stale coefficients. Keep the host and pedal-specific models separate. |
| [pywdf](https://github.com/gusanthon/pywdf/blob/3a1dac97e07e4408786a2a918f79f5e27813d319/pywdf/core/rtype.py) · MIT | Optional offline cross-check of wave direction and port indexing. Its adaptor accepts a supplied scattering matrix. Reusing our matrix cannot independently verify its derivation. |
| [Faust wdmodels](https://github.com/grame-cncm/faustlibraries/blob/dd15f84248c87cd90a9f7c5d7dc32ceb6b86f7a0/wdmodels.lib#L2513-L2605) · [STK terms](https://github.com/grame-cncm/faustlibraries/blob/dd15f84248c87cd90a9f7c5d7dc32ceb6b86f7a0/licenses/stk-4.3.0.md) | A future target for a validated connection tree. Check the [polarity convention](https://faustlibraries.grame.fr/libs/wdmodels/) and retain notices. A six-port example still requires the correct circuit matrix. |
| [Xyce](https://github.com/Xyce/Xyce/tree/69b987840a143cf20162421e5011db7a9580c437) · GPLv3 | Optional independent offline simulator. Use a separate deck writer and check model defaults, thermal voltage and step ceiling before comparing. See [MNA and voltage limiting](https://xyce.sandia.gov/files/xyce/Xyce_Math_Formulation.pdf) and the [7.10 reference guide](https://xyce.sandia.gov/download/2068/). |
| [NodalDKFramework](https://github.com/jardamacak/NodalDKFramework/blob/6dd33beb14b2a8cb86c99b77b76d5161828a47bf/DKmodel.m) · GPLv3 or custom noncommercial terms | Reference for incidence matrices and nonlinear state reduction. Avoid importing the MATLAB runtime, code or default convergence threshold into the MIT implementation. |

## Two-port experiment

A separate NumPy solver used trapezoidal capacitor companions and a joint Newton solve. Both junctions use the project's static Shockley assumptions at 27 °C. The reference is ngspice 44.2 at IN and OUT with a piecewise-linear 48 kHz input and maximum step of 1/32 sample. The [ngspice manual](https://ngspice.sourceforge.io/docs/ngspice-manual.pdf) distinguishes maximum step from output interval in section 11.3.10. Each 480-sample run starts from rest, peaks at 1 V and ends with 96 silent samples. Higher-rate runs interpolate that same input and measure at the original timestamps. No gain, delay or offset fit was used.

| Internal rate | 1 kHz burst peak / RMS error | Bipolar ramp peak / RMS error | Maximum Newton updates, burst / ramp |
| --- | --- | --- | --- |
| 48 kHz | 2.332 / 0.501 mV | 0.144 / 0.0257 mV | 5 / 3 |
| 96 kHz | 0.641 / 0.137 mV | 0.0332 / 0.00607 mV | 4 / 3 |
| 192 kHz | 0.161 / 0.0336 mV | 0.00818 / 0.00151 mV | 3 / 3 |

Every correct run met 5 mV peak, 1 mV RMS and 1% relative RMS error. Grounding C1 in the candidate alone raised burst peak error to **566.8 mV**. Feeding raw resistor labels `2k2` and `4k7` to ngspice instead of normalized `2.2k` and `4.7k` raised it to **25.6 mV** on this installation. A converged current balance can still describe the wrong circuit. These are simulated voltages. Higher-rate point sampling leaves anti-alias filtering, latency and hardware agreement untested.

## Offline coupled solver

The [offline solver](../circuit2dsp/coupled.py) partitions a normalized graph by diode terminals. At each internal rate it eliminates the linear interior once and retains its loading in the reduced matrix. Newton solves all active nodes together. It limits each junction voltage update to 0.1 V, checks the undamped current residual against 1 pA and allows 32 updates. Only a successful step advances the capacitor histories. A failed step stops the comparison and preserves the previous state.

The [three-port fixture](../fixtures/solver/floating_bridge.cir) has two grounded diodes and a third between A and OUT. The solver eliminates B, recovers it for every sample and checks it independently against ngspice. The JSON preserves the graph, directed pins, component identifiers, input digest, normalized deck, voltage probes and worst iteration count. The offline path accepts fixed resistors, capacitors and built-in static junctions with a well-conditioned passive matrix at DC and each sample rate. Limits are 32 parts, 12 unknown voltages and ±1 V at IN.

### Reproduce locally

Run from the repository root in the [build environment](build.md). Use a new output path for each run.

```sh
python scripts/compare_coupled.py fixtures/solver/floating_bridge.cir --out build/bridge-probes.json
python -m unittest discover -s tests -p 'test_coupled.py' -v
```

Each node must pass the existing 10 µV DC limit at 201 input levels from −1 to +1 V. For each of the two transient stimuli above, all probes must meet the existing 5 mV peak, 1 mV RMS and 1% relative RMS limits at 48, 96 and 192 kHz. Sampling at the original knots preserves raw timing and gain. A failed limit returns a nonzero exit status with the measured report. Invalid circuits and exhausted iterations stop before a report is written.

| Circuit | Probes | Peak DC error | Peak burst error at 48 / 192 kHz |
| --- | --- | --- | --- |
| [Input coupling](../examples/diode_ac_coupled.cir) | A, OUT | <0.001 µV | 0.633 / 0.039 mV |
| [Two shunts](../examples/diode_bridge_ladder.cir) | A, OUT | 2.43 µV | 3.321 / 0.233 mV |
| [Floating bridge](../fixtures/solver/floating_bridge.cir) | A, B, OUT | 3.94 µV | 1.377 / 0.078 mV |

Values are maxima over the listed probes. The two-shunt table above measures OUT alone. Grounding the bridge capacitor in the candidate alone fails by over 0.5 V at OUT. Substituting DGE for D3 in the floating bridge produced 13.18 µV peak DC error in this environment, outside the limit. Keep the three-port path offline. Compiled Vult, live deadlines, anti-alias filtering and physical behavior remain unverified for this topology.
