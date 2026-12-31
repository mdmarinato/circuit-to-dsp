# Len Popp Unity-Gain Mixer / Precision Adder: source audit

Original [pinned project](https://github.com/Len42/Synth/tree/df2c9bce0b41f2facde5b948054e239a5dcf9d07/modules/Adder), author Len Popp, CC BY 4.0 as declared in its README. This is a review lane, not a playable mono catalog entry, not a physical certificate, and not a substituted circuit. Source and vendor files were read locally; only derived numerical and graph facts are stored.

## Checkpoint 199

Pinned original two-sheet source: 52 components, 31 nets and 176 declared contacts; the original excluded A1 cable is explicitly pinless, not reconstructed. All observed declared contacts represented; native hierarchy closure two files. Source topology only, not device certification.

[Measured receipt](../database/source-revision-audits/len-adder-hierarchy-199.json).

## Checkpoint 200

Same-revision board contains all 176 numbered pad identities, 51 electrical reference values and four separate padless graphics. Every contact partition matches (31/31), but 10 net partitions are renamed, yielding 36 contact-label differences. Exact declared facts are **not** equal. No copper continuity certificate.

[Measured receipt](../database/source-revision-audits/len-adder-pcb-partition-200.json).

## Checkpoint 201

DRC with the original pinned four-file project closure reports 84 general warnings, 13 unconnected errors and 89 schematic parity warnings (49 field, 36 label and 4 extra footprint). Dependencies two of two. Findings never waived; no physical or fabrication approval.

[Measured receipt](../database/source-revision-audits/len-adder-drc-hierarchy-201.json).

## Checkpoint 202

Exact native six unity input buffers, two inverting summing stages and two remote-sense inverters use TL074BCN and TL072BCP. Their official single-op-amp macro originals refuse on ngspice POLY; a separate exact algebraic translation produces 1,344 AC observations per variant with eight masks and two rail levels. Maximum deviation from independent high-gain ideal is 0.0105481 dB and 4.810475 degrees; idle output zero. Nominal fixed external source 1 kΩ, outputs 47 kΩ / 100 kΩ. No package, LED, rail impedance or physical qualification.

[Measured receipt](../database/source-revision-audits/len-adder-signal-202.json).

## Checkpoint 203

Actual 5.6 pF compensation capacitors C1/C2 connect raw op-amp output before 270 Ω to inverting input. Across 168 measured output observations, omitting them shifts phase up to 0.832410854 degrees; incorrectly moving them past the series resistor shifts phase up to 0.026376359 degrees. Both alterations detected without changing the original. No whole-device claim.

[Measured receipt](../database/source-revision-audits/len-adder-compensation-203.json).

## Checkpoint 204

Disjoint fixed training (7) and held-out (8) frequency grids: 360 actual AC output observations. All twelve one-pole candidates fail the 0.001 dB gain gate. All twelve stable 2/3-order rational fits pass the fixed 0.001 dB / 0.05-degree holdout; largest held-out gain and phase residual below 1.4e-11 dB / 4.7e-12 degrees. All-plugged fixed-boundary fit only.

[Measured receipt](../database/source-revision-audits/len-adder-fit-204.json).

## Checkpoint 205

All 64 input jack masks, six basis drivers, two rails: 768 basis cases and 10,752 measured AC output values. All pass the prior fit without refitting, including 384 active cases and zero idle output. The 0.001 dB / 0.05-degree / 1e-12 V thresholds are not widened. Fixed source/load and small-signal only, not insertion transient or complete device.

[Measured receipt](../database/source-revision-audits/len-adder-masks-205.json).

## Checkpoint 206

Vult JavaScript and standalone native six-input/two-output callbacks compiled at 48/96/192/384 kHz. Of 360 nominal observations, 228 pass both implementations; 300/300 mapped within-coverage observations pass, 60 outside fitted range refused. 48 kHz 30/40 kHz Nyquist observations explicitly excluded. Independent reset and cross-bus zero. No plugin/DAW or physical qualification.

[Measured receipt](../database/source-revision-audits/len-adder-discrete-206.json).

## Checkpoint 207

Full source population ledger: 33 signal-partial, 5 indicator-unmodeled, 12 power/cable-unmodeled and two logical mating connector components. 13 mating contact pairs; J4.TN/J8.TN explicit no-connects; A1 pinless. Actual copied-source indicator feedback, mating contact and power-header mutations all refuse. Official Kingbright WP937GYW V.11B datasheet identifies the LED and typical values, not a verified SPICE model; no LED behavior, package coupling, connector physics or full DSP claimed.

[Measured receipt](../database/source-revision-audits/len-adder-scope-207.json).

## Checkpoint 208

Actual causal 48 kHz six-input/two-output host with 1x/2x/4x/8x and both rails: 384 response observations. At fixed bounds, JS/native absolute and wire-relative verdicts agree: 60/96, 60/96, 84/96, 96/96 respectively. Causal extra latency 64 base samples for 2x/4x/8x, zero cross-bus and partition difference. The 8x result still applies only to all-plugged small-signal fixed boundaries, not a full device.

[Measured receipt](../database/source-revision-audits/len-adder-host-208.json).

## Checkpoint 209

Actual causal 8x, all 64 fixed jack masks, six simultaneous distinct 0.05 V sine stimuli and both rails: 1,536 active/idle comparisons each JS/native, all pass; 384 active and worst native idle below 9.1e-10 V. Maximum native gain/phase error 0.000225 dB / 0.01068 degrees. Mask boundary is external explicit zeroing, not dynamic jack insertion, high amplitude or physical transient qualification.

[Measured receipt](../database/source-revision-audits/len-adder-multitone-209.json).

## Checkpoint 210

Frozen signal fit tested at six explicit source/load boundaries: 1,008 AC observations, 72 basis cases. Baseline 12/12; 100 Ω and 10 kΩ source each 0/12 (gain), two 10 kΩ loads 0/12 (phase); 1 MΩ two loads and swapped nominal loads each 12/12. No fit or threshold changed. Keep exact qualified source/load boundary until separate modeling and validation; no whole-device promotion.

[Measured receipt](../database/source-revision-audits/len-adder-loading-210.json).

## Checkpoint 211

Analytic explicit source loading, from original 1 MΩ input bias only: disjoint 330 Ω, 3.3 kΩ, 33 kΩ holdouts at fixed original output loads, 36 basis cases and 504 AC observations. Frozen fit 0/36; separate explicit ratio (1 MΩ + 1 kΩ)/(1 MΩ + Rs) passes 36/36 without refitting (worst gain 2.70e-7 dB, phase 2.07e-8 degrees). Prior refusals preserved, output loads still fixed; no physical or original macro qualification.

[Measured receipt](../database/source-revision-audits/len-adder-source-loading-211.json).

## Checkpoint 212

Independent loaded output impedance by signed AC current injection at original loaded outputs: 112 port observations, zero sign or cross-port error. On distinct 22 kΩ/22 kΩ, 220 kΩ/220 kΩ, 33 kΩ/68 kΩ loads, 504 output AC observations across 36 basis cases; both frozen and corrected pass all, corrected residual <2.5e-12 dB / 6e-13 degrees with no refit. Frequency-point relation only, not a compiled port, nonlinear behavior or physical measurement.

[Measured receipt](../database/source-revision-audits/len-adder-output-loading-212.json).

## Checkpoint 213

Separate disjoint low-load stress holdout 8.2 kΩ/12 kΩ, 15 kΩ/6.8 kΩ, 5.6 kΩ/18 kΩ at 1 kΩ source: 36 basis cases, 504 AC observations. Frozen 12/36 pass (group 0/6/6), corrected 36/36 using the unchanged CP212 impedance points, worst frozen phase 0.122 degrees. Preserves refusals, no operating-rating endorsement, no compiled port or physical claim.

[Measured receipt](../database/source-revision-audits/len-adder-output-stress-213.json).

## Checkpoint 214

Independent signed-port AC frequency grids (7 training, 8 disjoint holdout), 120 measured outputs. Four port/rail identities and four fixed fit orders: linear and quadratic polynomial 0/8 combined, stable rational 2/1 and 3/2 8/8. 2/1 worst absolute 1.16e-6 Ω and relative 5.23e-6, 3/2 worst 3.46e-11 Ω. Fixed 0.001 Ω / 0.001 relative limits, no fitting on holdouts; AC impedance model only, not generated DSP.

[Measured receipt](../database/source-revision-audits/len-adder-impedance-fit-214.json).

## Checkpoint 215

Independent new source/load/frequency combinations, 36 basis cases, 432 actual translated-vendor AC values. Frozen 0/36, source-only 30/36, load-only 0/36, composed source ratio and independently fitted 2/1 loaded impedance 36/36 without refit (max gain 1.80e-7 dB, phase 1.28e-8 degrees). Both boundary corrections matter; no compiled or physical claim.

[Measured receipt](../database/source-revision-audits/len-adder-combined-boundary-215.json).

## Checkpoint 216

Continuous composition stability audit over all observed per-output load values, 96 cases. Despite accurate AC fits, 44 corrections have positive poles: 2/1 34 stable, 10 unstable, 4 identity; 3/2 10 stable, 34 unstable, 4 identity. Tiny leading coefficient preserved and fails closed. 52 stable/identity are eligible only for a future discrete study; no DSP export, no arbitrary pole cancellation or physical claim.

[Measured receipt](../database/source-revision-audits/len-adder-load-stability-216.json).

## Checkpoint 217

Extended translated-vendor small-signal injection observations (15 training, 15 disjoint heldout, through 10.24 MHz simulated only); 240 measured outputs, four proper orders and four rail/ports. All load compositions stable for proper fits, but orders 1-3 0/12 holdout pass; 4/4 4/4 pass (max absolute 0.000319 Ω extended, 3.28e-6 Ω audio, relative 1.19e-6). Qualified only for discrete study of enumerated load bounds; no high-frequency physical qualification or DSP yet.

[Measured receipt](../database/source-revision-audits/len-adder-proper-impedance-217.json).

## Checkpoint 218

Fresh proper 4/4 correction plus original source ratio and signal fit at distinct source/load/frequency combinations: 432 AC observations, 36 basis cases; frozen 0/36, composed stable/identity 36/36, max gain 3.83e-7 dB, phase 2.36e-8 degrees. Explicit 1 MHz impedance normalization; separate polynomial versus direct point correction agrees within 3.34e-16. Unreviewed load refused before running ngspice. No generated DSP or hardware yet.

[Measured receipt](../database/source-revision-audits/len-adder-proper-combined-218.json).

## Checkpoint 219

Actual Vult JS/native for three exact independently qualified boundaries, 24 rate/rail/boundary hosts, 16,384 impulse samples per basis, 1,080 nominal comparisons. Both pass 684/1080 nominal and 900/900 mapped within coverage; 180 outside mapped coverage refused. Nominal refusals unchanged by mapping, explicit Nyquist exclusions, zero cross-output. Separate stable proper port sections, no cancellation or global load extrapolation; standalone code only, no DAW/hardware.

[Measured receipt](../database/source-revision-audits/len-adder-boundary-discrete-219.json).

## Checkpoint 220

Pinned official Kingbright WP937GYW V.11B datasheet page 3 vector chart: 13 selected factual typical 25 C forward-voltage observations, each with conservative graphic-stroke reading interval (not actual component tolerance). Page 1 visually reviewed anti-parallel polarity: green anode pin2/cathode pin1, yellow anode pin1/cathode pin2. 20 mA readings consistent with data-sheet table; no invented vendor SPICE, reverse current, dynamic capacitance or physical behavior.

[Measured receipt](../database/source-revision-audits/len-adder-led-curve-220.json).

## Checkpoint 221

Exact TL072 indicator pickup/polarity, 1 kΩ current feedback and original ±12 V supply verified. Ideal static feedback calculation using only the sampled/interpolated typical forward graph: 34 rail/signal scenarios, 20 within ideal rail ceiling (not real swing), 10 outside observed current graph refused, 3 exceed ceiling, 1 crosses graphical interval. +10 V at ±12 V demands 12.015-12.045 V output magnitude; -10 V graph interval crosses 12 V; ±15 V is an explicit diagnostic alternative. No clamp threshold, nonlinear macro, physical or LED behavioral certificate.

[Measured receipt](../database/source-revision-audits/len-adder-led-compliance-221.json).

## Checkpoint 222

72 actual isolated translated TL072 DC operating points using imposed typical LED voltage constraints (center/lower/upper) and original 1 kΩ feedback; 72 observed, 60 consistent with assumed chart current. Original ±12 V diagnostic 24/36 consistent, 12/36 at ±10/11 V are inconsistent and refused as LED solutions; ±15 V bench 36/36 consistent. Voltage constraint is explicitly not a diode model; no reverse/low-current/dynamic behavior or physical claim.

[Measured receipt](../database/source-revision-audits/len-adder-led-dc-222.json).

## Checkpoint 223

Exact power ledger confirms all 10 capacitor values and polarity plus four package rail pin pairs. Ideal capacitance 10.4 µF per rail; 336 AC vector observations using explicit ideal bench voltage sources. Original ideal admittances agree within 1.4e-17 A; omitting C5 or changing C3 detected on positive rail and negative rail remains unchanged. Only ideal decoupling capacitors, no supply impedance, ESR, cable/package coupling or physical claim.

[Measured receipt](../database/source-revision-audits/len-adder-power-caps-223.json).

## Checkpoint 224

Actual causal 48 kHz host at three exact source/load boundaries, four factors, both rails, 24 hosts and 1,152 AC observations. JS/native absolute and wire-relative: 1x 180/288, 2x 180/288, 4x 252/288, 8x 288/288; 64 samples latency at factor >1, zero cross-bus/partition difference. Peak JS/native impulse difference 6.87e-6 V retained (not bit-identical); only all-plugged small-signal bench AC qualification, no physical or plugin.

[Measured receipt](../database/source-revision-audits/len-adder-boundary-host-224.json).

## Checkpoint 225

448 actual translated signal macro AC vectors for explicit independent ideal rail and two signal-drive controls, with/without original decoupling. Rail cap-current differences agree with independent ideal capacitance within 8.89e-16 A; output unchanged by caps on ideal rail. Supply-drive output response observed up to 15.94 µV per 1 V AC perturbation in this macro scope, not real device PSRR. U3 LED, common package/supply impedance/ESR/cable and hardware remain unqualified.

[Measured receipt](../database/source-revision-audits/len-adder-supply-perturbation-225.json).
