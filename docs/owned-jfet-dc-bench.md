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
