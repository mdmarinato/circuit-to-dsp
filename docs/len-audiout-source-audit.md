# Len Popp Audiout source audit

## Checkpoint 281

Intake of the original [Len Popp Audiout stereo output module](https://github.com/Len42/Synth/tree/df2c9bce0b41f2facde5b948054e239a5dcf9d07/modules/Audiout) from the already registered source, exact pinned commit and all five original files. Author item-level CC BY 4.0 confirmed in pinned README. The module specifies two inputs with left-to-right mono normal, independent headphone/line level controls, stereo headphone output and balanced stereo line outputs, and requires +5 V in addition to ±12 V. These are source descriptions, not validated electrical behavior.

Original native hierarchy dependency closure: two files and two declared instances. Actual KiCad netlist exported without diagnostic or modification. Literal and strict contact coverage independently agree: 58 components, 47 nets, 199/199 declared unit contacts, 20 cross-instance nets, zero pinless or absent contacts. The same-revision PCB comparator **refuses** four anonymous unassigned plated pads (two each RV1/RV2); identity/function not guessed. The original circuit is not source-certified, playable, DSP-qualified or physically verified. This adds a new *registered observed-blocked source case*, not a fictitious playable/stereo or AUX profile. Next actual original project DRC, literal power/output/normal ledger, and isolated signal and load validation with original component models.

[Exact pinned source intake receipt](../database/source-revision-audits/len-audiout-intake-281.json).

## Checkpoint 282

Actual original four-file project KiCad 10.0.8 DRC (temporary exact snapshot; original source unchanged), exit 5. 82 general warnings (62 library-footprint, 11 silk-edge, seven silk-overlap, two dangling tracks), 18 unconnected errors, 105 schematic parity warnings (four extra footprints, 58 symbol/field mismatches, 43 net conflicts). The unconnected labels include both balanced line output pairs and both headphone output nets. These are reported same-net label findings, not a claim about a fabricated PCB. Retain all diagnostics including the separate four anonymous plated-pad comparator refusal. No copper, source, whole circuit or physical qualification.

[Actual original Audiout DRC receipt](../database/source-revision-audits/len-audiout-drc-282.json).

## Checkpoint 283

Complete literal 58-component/199-contact ledger, independently check every original terminal and 45 literal resistor/capacitor values. Original J1 normal grounded, J2 normal left input, J3 stereo phones tip/ring/sleeve, J4/J5 separate balanced positive/negative/sleeve terminals. Two original dual 100 kΩ Alpha RD902F-* pots (four tracks, taper unspecified); input 10 µF coupling, 150 kΩ/47 kΩ first inverting stage with literal 47 pF parallel feedback, 10 kΩ feeds from headphone-preamp to line pot, exact 43.2 kΩ inverting/10 kΩ and 33.2 kΩ noninverting feedback branches, four 100 Ω output resistors. U2 TL072BCP and U3 TL074BCN on ±12 V; U4 LM4808MX/NOPB on +5 V, literal two 100 kΩ divider and 1 µF bypass, two 4.7 µF input and 220 µF output coupling capacitors, 3.9 kΩ signal/feedback resistors. All three rail decoupling networks and sixteen power connector contacts retained; CV/gate/unused contacts explicit unconnected. Both 18-pin mating connectors agree on 17 connected pairs and one separately unconnected pad. Six copied XML mutations (normal, ring, headphone coupling, +5 V amplifier supply, line pot wiper, mating pin) all rejected. No gain/phase, headphone load/drive, op-amp or power behavior inferred, no physical certification.

[Complete actual original Audiout contact ledger and mutation controls](../database/source-revision-audits/len-audiout-topology-283.json).

## Checkpoint 284

Actual isolated ngspice AC diagnostic with the complete literal signal passive network, ideal feedback amplifiers and ideal ±12/+5 V rails explicitly used as **test replacements** (not TL072, TL074 or LM4808 device models). All four fixed input masks, two pairs of dual-pot resistance-position profiles, two basis drivers, two distinct external bench load pairs (32 Ω phones/10 kΩ balanced differential and 250 Ω phones/600 Ω balanced differential), 1 kΩ source and explicit 100 kΩ common-mode terminal loads. Preserve the input normal, input/coupling capacitors, 47 pF compensation, line and headphone pot loads, balanced positive/negative branches, +5 V reference divider and headphone coupling. 32/32 cases, 3,360 complex AC probe observations across seven frequencies and 15 nodes, match independently derived ideal transfer including load and common-mode fixtures, maximum 9.46e-9 V (2e-6 V bound). Wrong right-normal, removed input coupling, removed compensation, and wrong balanced feedback controls all refused (0.968 V, 0.00160 V, 0.0811 V and 0.0366 V). No actual amplifier stability, current capability, nonlinear clipping, rail behavior, actual headphone drive, DSP or physical claim.

[Actual ideal isolated stereo AC bench](../database/source-revision-audits/len-audiout-ideal-284.json).

## Checkpoint 285

Exact official [TI LM4808 datasheet SNAS051D, May 2013](https://www.ti.com/lit/ds/symlink/lm4808.pdf), ordered LM4808MX/NOPB SOIC D0008A. Visually reviewed Figure 3 pin diagram: 1 OUT A, 2 A−, 3 A+, 4 ground, 5 B+, 6 B−, 7 OUT B, 8 VDD. Original U4 breakout footprint has two physical pad representations per numbered pin (SMD and through-hole), identical net within each pair; the local source/board pin grouping matches, but four literal net labels differ (2/3/5/6). This is local numbered pin/pad grouping, not copper or verified assembly. Figure 1 typical application also shows a 20 kΩ internal output-to-ground path per channel; do not silently assume that diagram constitutes an exact electrical model.

Official operating supply range 2–5.5 V; 6 V absolute max separate. At 5 V and 25 °C, no-load supply current 1.2 mA typical/3.0 mA max; typical 67 dB open-loop (5 kΩ load), 70 mA output current under <0.1% THD+N, 0.1 Ω output resistance, 0.3–4.7 V output swing with 32 Ω/0.1% THD+N; 1 kHz 0.1% THD+N output power 105 mW typical at 16 Ω and 70 mW typical/60 mW minimum at 32 Ω. Retain the distinct conditions, not extrapolated exact transfer. Official [product index snapshot](https://www.ti.com/product/LM4808) had zero directly linked static electrical-model archive/netlist extensions; no exact vendor electrical model retrieved, not proof of model absence. No fabricated LM4808, actual headphone drive, whole circuit or physical qualification.

[Exact manufacturer and local breakout evidence](../database/source-revision-audits/len-audiout-lm4808-285.json).

## Checkpoint 286

Actual original pinned manufacturer TL072/TL074 single-channel PSpice macros attempted together in the same source-bound Audiout circuit. Native ngspice reports undefined POLY model and circuit not parsed, despite zero command/status; original refusal preserved. Separate exact linear-POLY translation of the two TL072 first stages and four TL074 balanced line stages, nominal ±12 V and diagnostic ±15 V; +5 V LM4808 boundary remains explicitly ideal feedback only. No actual LM4808 substitute is introduced and no headphone-output verdict is recorded. 64 actual basis cases, 5,376 AC observations at 12 literal signal probes including headphone-pot wipers, all four input masks and both fixture loads. Under unchanged strict 0.001 dB / 0.05-degree ideal comparison, only 40/240 active path verdicts pass (the two source-input nodes); all 200 active post-input transfer verdicts fail; maximum 0.005467 dB / 1.643384 degrees. All 528 idle verdicts pass with observed zero. Finite balanced output poles/load and phase cannot be collapsed to the ideal response. Preserve all original/translated differences and ideal LM4808 boundary, no whole-device or physical qualification.

[Actual finite translated stereo line receipt](../database/source-revision-audits/len-audiout-vendor-line-286.json).

## Checkpoint 287

Actual independent ideal and translated finite stereo line differential/common-mode analysis, both channels patched, two pot profiles, two basis drivers and nominal ±12/diagnostic ±15 V; four explicit balanced fixture loads with common shunts: 600/10k/47k Ω differential with 100k Ω shunts, plus 10k Ω differential and asymmetric 10k/100k Ω shunts. Headphone processing remains the explicit ideal boundary with fixed 32 Ω diagnostic load. 32 cases and 896 terminal AC observations per variant, seven fresh frequencies. Differential gain error against ideal up to 0.004453 dB and phase up to 1.321351 degrees (600 Ω fixture). Maximum actual common-mode amplitude 1.020 mV at 600 Ω, 0.765 mV at 10k Ω, 0.748 mV at 47k Ω; symmetric ideal common mode below 1.59 nV. Asymmetric fixture: actual 1.404 mV, ideal 1.170 mV, complex difference up to 0.793 mV. These are terminal voltage decompositions for the specified external loads, not measured CMRR, output current or physical performance. All opposite-channel idle differential/common outputs exactly zero in the model. Do not collapse balanced opposite terminals into an ideal mono alias. Preserve original model and LM4808 refusals.

[Actual differential/common-mode line load decomposition](../database/source-revision-audits/len-audiout-balanced-load-287.json).

## Checkpoint 288

Disjoint 13 training/10 holdout grids, actual translated finite balanced line under the four explicit loads and both fixed input banks, 32 basis cases and 2,944 actual complex terminal observations. Separate positive, negative, differential and common derived responses: 128 active paths and 128 idle (all idle pass). Normalized proper rational fit population with no holdout refit. Orders 0/1, 1/2 and 2/3 each 0/128 pass; 3/4 passes 104/128 (all 32 each positive, negative, differential, only eight common); 4/5 passes 126/128 (two positive-path unstable/order-loss refusals, all 32 common/differential pass); 5/6 passes 5/128 (101 rank-deficient and 22 unstable/order-loss refusals). Maximum passing 4/5 gain/phase error 7.13e-7 dB/3.91e-6 degrees. Tiny common-mode cancellation is not certified from terminal/differential passes alone; separate fits can disagree with the same terminal identities, so a coherent reconstruction is required before compiling. Original TL macros and ideal LM4808 boundary claims unchanged; no actual whole device or physical claim.

[Disjoint finite balanced terminal/differential/common fits and refusals](../database/source-revision-audits/len-audiout-line-fit-288.json).
