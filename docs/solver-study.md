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

### Reproduce locally

Run in the [build environment](build.md) from the repository root. The fixture is included below so this check also works before [PR 68](https://github.com/mdmarinato/circuit2dsp/pull/68) lands. The two columns of `B` are the directed capacitor connections at nodes A and OUT.

```sh
python - <<'PY'
import numpy as np
from circuit2dsp.circuit_graph import parse_text_netlist, to_netlist
from circuit2dsp.diodes import THERMAL_V
from scripts.spice_decks import diode_traces

raw = """.netlist
R1 in a 2k2
R2 a out 4k7
R3 out 0 47k
D1 a 0 DSI
D2 0 out DSCHOTTKY
C1 a out 100n
C2 out 0 47n
.end"""
deck = to_netlist(parse_text_netlist(raw))

def solve(signal, fs, grounded):
    B = np.array([[1., 0.], [0. if grounded else -1., 1.]])
    g = 2 * fs * np.array([100e-9, 47e-9])
    G = np.array([[1/2200 + 1/4700, -1/4700], [-1/4700, 1/4700 + 1/47000]]) + (B*g) @ B.T
    saturation = np.array([1e-12, -1e-7])
    slope = np.array([1., -1/1.05]) / THERMAL_V
    v, history, out, worst = np.zeros(2), np.zeros(2), [], 0
    for x in signal:
        rhs = np.array([x/2200, 0]) - B @ history
        for step in range(12):
            residual = G @ v + saturation * np.expm1(slope*v) - rhs
            if np.max(np.abs(residual)) <= 1e-12:
                break
            jacobian = G + np.diag(saturation * slope * np.exp(slope*v))
            v -= np.linalg.solve(jacobian, residual)
        else:
            raise RuntimeError("Newton did not converge")
        history = -history - 2*g*(B.T @ v)
        worst = max(worst, step)
        out.append(v[1])
    return np.array(out), worst

n = np.arange(480)
burst = np.where(n < 384, np.sin(2*np.pi*1000*n/48000), 0)
ramp = np.interp(n, [0, 48, 144, 240, 336, 384], [0, 1, 1, -1, -1, 0])
for x in (burst, ramp):
    reference = diode_traces(deck, x, 48000, sweep=False)[2]
    for k, grounded in [(1, False), (2, False), (4, False), (1, True)]:
        y, steps = solve(np.interp(np.arange(479*k+1)/k, n, x), 48000*k, grounded)
        diff = y[::k] - reference
        peak, rms = np.max(abs(diff)), np.sqrt(np.mean(diff**2))
        relative = rms / np.sqrt(np.mean(reference**2))
        print(k, grounded, peak*1000, rms*1000, relative, steps)
        assert (peak <= .005 and rms <= .001 and relative <= .01) == (not grounded)
    direct = diode_traces(raw, x, 48000, sweep=False)[2]
    print("Unnormalized deck peak error in mV", 1000*max(abs(solve(x, 48000, False)[0] - direct)))
PY
```
