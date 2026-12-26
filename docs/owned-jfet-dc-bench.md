# Authored nJFET shunt attenuator: offline DC bench

Run `python -m scripts.check_owned_jfet_attenuator` with libngspice.
This authored circuit feeds the output through 1 kΩ; the output sees 10 kΩ
to return and an nJFET shunt (D = output, G = declared external gate bias,
S = return). The source-input sweep is −80 to +80 mV in 10 mV steps, at
three separately held gate biases: −1.6, −0.8 and −0.4 V relative to return.
For the inverse channel, VGS is relative to the lower of D and S. The
predeclared internal guards are −1.61 ≤ VGS ≤ −0.31 V, |VDS| ≤ 80 mV,
and |VDS| strictly below VGS − VTO. The gate cannot forward-bias either
junction within this bench. Cgs and Cgd are zero in the oracle; gate
diode saturation current is 1e−18 A; no gate dynamics or capacitance
are claimed. Both simulation and nominal model use 27 °C; temperature
variation, self-heating, transient time, noise and cutoff/saturation
behavior are outside scope.

The signed triode law uses magnitude
BETA · (2(VGS − VTO) − |VDS|) · |VDS| · (1 + LAMBDA·|VDS|),
with signed current flowing from D to S. Solve the loaded output through
KCL, without a fitted parameter. The separate ngspice deck uses its native
level-1 J with literal authored VTO = −2 V, BETA = 450 µA/V²,
LAMBDA = 0.025/V, and zero intrinsic series resistors. The ngspice solver
uses tight convergence tolerances: default settings gave a few µV of
isolated sweep-point error, exceeding the declared 0.2 µV bound. Neither
the bench limits nor the device parameters were relaxed to make it match.

| Gate (V) | OUT/IN at −80 mV | OUT/IN at +80 mV |
|---|---:|---:|
| −1.6 | 0.673508 | 0.696677 |
| −0.8 | 0.455087 | 0.462033 |
| −0.4 | 0.391355 | 0.395745 |

Across 51 DC points, maximum output error was 1.18 nV (limit 0.2 µV),
KCL residual at the independently simulated voltage was 1.69 pA (limit
0.5 nA), and the largest gate current was 3.26 pA (limit 0.1 nA). The
half-BETA mutation differed by 12.52 mV (separation floor 1 mV). Sign is
preserved; this is an attenuation result, not a symmetric transfer claim.

No hardware was tested. These constants do not identify a real part or
reverse-engineer any particular circuit. No DSP, Studio converter,
import behavior, audio, or external qualification cohort changes here.

## External load capacitance: separate authored transient

Run `python -m scripts.check_owned_jfet_transient`. The input is a fixed
+60 mV DC. Add exactly 100 nF from OUT to return, retaining 1 kΩ series and
10 kΩ shunt load. Intrinsic JFET Cgs/Cgd remain zero. The gate moves from
−1.6 to −0.4 V over 200–210 µs, then returns over 700–720 µs, always
reverse-biased. Both runs start at the DC bias point; the early and late
slopes are a property of this authored load and gate protocol, not a
measurement of an effect's attack or release.

The Python comparator integrates the existing loaded KCL with explicit
RK4 at 0.1 µs, and the independent literal native-J ngspice deck uses
a maximum step of 0.2 µs at 27 °C. Predeclared limits were 2 µV at 14
named probes bracketing both ramps, and 2 pC integrated KCL discrepancy
on every consecutive probe interval using the independent trace. The
zero-capacitance quasi-static mutant had to miss by more than 5 mV at
one of the two post-ramp probes. Results: 0.056 µV, 0.0052 pC and
12.60 mV, respectively. Reproducible oracle deck SHA-256:
`df393e9ddd713ddf8187d8ee336c25ba945f9e58d8ad886ec78650173c7976a7`.

This is a one-direction DC-bias transient with a known external
capacitance. It says nothing about actual JFET gate dynamics, an imported
device, physical hardware, audio or a real-time DSP implementation.

## Exact owned-profile C99 export

```sh
python -m circuit2vult.owned_jfet_dc fixtures/owned-jfet/shunt-dc.json --out /tmp/owned-jfet-dc.c
cc -std=c99 -pedantic -Wall -Wextra -Werror -O2 /tmp/owned-jfet-dc.c -lm -o /tmp/owned-jfet-dc
/tmp/owned-jfet-dc -0.045 -0.8
```

The declaration names D/G/S and all referenced nodes. This first exporter
accepts only the exact authored topology, units, nominal model and windows
above; it never infers pin roles, interprets SPICE input, or exports a changed
network. Output is one numerical DC voltage, not a stream processor. The
standalone program checks both voltage arguments before emitting anything.
An unqualified declaration fails before creating a C file, and an existing
output file is never overwritten.

The real C99 output is compiled strictly and independently compared against
native J on six previously unused voltages (±15, ±45 and ±75 mV) at each of
the three qualified gate biases. All 18 comparisons and KCL checks meet the
same limits as the DC bench. This does not export the separate capacitor
transient or establish a physical, sound, compressor or Studio claim.

## Moving gate: external capacitive feedthrough holdout

Run `python -m scripts.check_owned_jfet_feedthrough`. Extend only the authored
transient fixture above: apply both +60 mV and −60 mV fixed input biases and
add 1 nF from the driven gate to OUT. Keep the 100 nF grounded load and zero
intrinsic JFET capacitances. A slope term appears in the OUT KCL:
`(Cload + Cbridge) dVout/dt = Iresidual + Cbridge dVgate/dt`.
The RK4 grid splits at gate ramp boundaries; the separate native ngspice
deck stamps a literal capacitor between gate and OUT. Compare 16 fixed
probes per bias without fitting or aligning. Native step limits are 0.2 and
0.1 µs; analytical steps are 0.05 and 0.025 µs.

| Result | −60 mV bias | +60 mV bias |
| --- | ---: | ---: |
| Worst OUT error vs. ngspice | 0.024 µV | 0.077 µV |
| Worst native step-refinement difference | 0.068 µV | 0.226 µV |
| Worst consecutive probe-interval charge error | 0.0018 pC | 0.0091 pC |
| Worst OUT error with the 1 nF bridge grounded | 10.136 mV | 10.185 mV |

Limits match the earlier transient's 2 µV voltage and 2 pC charge
bounds, with a 1 µV refinement ceiling. Grounding the bridge keeps total
OUT capacitance at 101 nF but must differ by at least 5 mV, isolating
feedthrough from constant loading. This check covers a declared **external**
capacitor only; it neither models intrinsic JFET charge nor validates a
compressor, an untouched external schematic, physical hardware or DSP export.
