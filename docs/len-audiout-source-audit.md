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
