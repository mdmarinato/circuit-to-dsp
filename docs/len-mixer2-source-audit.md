# Len Popp Dual Mixer source audit

## Checkpoint 256

Original [Len Popp Dual Mixer](https://github.com/Len42/Synth/tree/df2c9bce0b41f2facde5b948054e239a5dcf9d07/modules/Mixer2), author CC BY 4.0, two literal reachable sheet files, same-revision PCB/project/README. Actual KiCad export without diagnostic; unique literal contact inventory 82 components, 44 nets, 226/226 declared unique contacts. Both strict schematic and board classifiers refuse missing or duplicate declared unit pins. Eleven explicit pinless components: excluded cable, six screw/standoff hardware items and four custom non-connected mounting holes. Review each by exact library, declaration, and board/BOM exclusion rather than allowing arbitrary pinless symbols.

Original board has 20 anonymous pads: 16 unassigned plated pot pads and four nonplated mounting holes. Original DRC exit 5: 89 general warnings, 18 unconnected errors, 114 parity warnings (4 extra footprints, 67 fields, 43 net conflicts). No original source modified, no source or physical certification.

- [Literal source intake and strict refusal](../database/source-revision-audits/len-mixer2-intake-256.json)
- [Original DRC receipt](../database/source-revision-audits/len-mixer2-drc-256.json)

## Checkpoint 257

The original strict schematic refusal is retained in its receipt. Separate narrow parser recognition of three exact reviewed mechanical symbols requires unique pinless library declaration, correct H reference/value/footprint, exact board/BOM exclusion and an empty single unit. It does not assign a net to any of them. Replayed exact original source now yields strict declared contact coverage: 82 components, 44 nets, 20 cross-sheet nets, all 226 declared contacts represented, 11 explicit pinless refs. Same PCB still refuses anonymous electrical pad. Six copied actual XML mutations (removed exclusion, wrong mounting footprint, added library pin, contact on pinless, unknown identity, duplicate library) refused. No arbitrary missing-pin exemption, PCB or source certification.

[Same-original narrow mechanical replay](../database/source-revision-audits/len-mixer2-mechanical-257.json).

## Checkpoint 258

Complete literal 82-component/226-contact ledger: eight 100 kΩ level pots (resistance positions only), six grounded input jack normals, J4 output normal through R15 to second summing node and J8 explicitly unconnected normal, 18 mating pin identities. Four literal 5.6 pF feedback compensation capacitors, two 51 Ω output resistors, exact 1N4148 detector branches with 100 nF / 100 kΩ, two original WP59SURKCGKW indicators, TL074BCN and TL072BCP parts, 75 kΩ / 11 kΩ / 36 kΩ / 200 Ω reference divider. Preserve every path; no guessed detector conduction, LED threshold, pot taper or actual rail. Five copied XML controls (pot wiper, output normal, compensation, LED polarity, mating) refused. Original PCB and physical claims remain blocked.

[Literal full contact ledger and mutations](../database/source-revision-audits/len-mixer2-topology-258.json).

## Checkpoint 259

Actual ideal AC reduced signal bench, explicit open detector branch only (not an asserted state of the original diodes). Literal four 5.6 pF feedback caps, actual loaded 100 kΩ pots in two fixed resistance profiles, 1 kΩ source, 100 kΩ external fixture load, selected 16 of 64 input masks, both J4 positions, six basis drivers. 384/384 cases pass independent analytic transfer over 16,128 complex probes; max 2.79e-8 V. Omitted first feedback-cap control fails by 0.0551 V. No actual diode conduction, finite amplifier, remaining masks, LED thresholds or hardware validation.

[Ideal reduced signal receipt](../database/source-revision-audits/len-mixer2-ideal-259.json).

## Checkpoint 261

Original 1N4148-T50R detector/protection positions and WP59SURKCGKW dual LEDs reviewed against exact official [onsemi 1N914/D Rev. 6, September 2024](https://www.onsemi.com/download/data-sheet/pdf/1n914-d.pdf) and [Kingbright WP59SURKCGKW V20A, March 2025](https://www.kingbrightusa.com/images/catalog/SPEC/WP59SURKCGKW.pdf). Source diode K/A, LED pin 1 red anode, 2 common cathode, 3 green anode, and original numbered pads checked, no assembly/copper claim. Visually confirmed vector graph observations: nine family-typical diode forward readings at 25 C, 1–100 µA (1 µA 0.27309 V, 100 µA 0.50206 V); eight per die 2–29 mA, graphical intervals only. At 20 mA LED table typical red/green 1.95/2.1 V, maximum 2.5 V each. Diode table maximum 1 V at 10 mA and 4 pF at zero reverse bias/1 MHz, distinct test conditions. Exact manufacturer electrical models not obtained; no extrapolation or physical detector/indicator claim.

[Manufacturer polarity and graph receipt](../database/source-revision-audits/len-mixer2-detector-evidence-261.json).

## Checkpoint 262

Actual independent analytic replay of the 48 previously untested complementary fixed input masks, both J4 positions, both resistance profiles and all six basis drivers. 1,152/1,152 additional ideal open-detector cases, 48,384 complex probes; max 2.79e-8 V. Combined with the retained CP259 receipt: all 64 fixed input masks, 1,536 separate cases and 64,512 observations pass. This expands fixed signal-scope coverage only, not actual detector diode state, finite amplifier, dynamic contacts or physical certification.

[Additional fixed-contact reference receipt](../database/source-revision-audits/len-mixer2-all-masks-262.json).

## Checkpoint 263

Actual unloaded source divider at ideal +12 and diagnostic +15 V, 75k/11k/36k/200Ω, agrees with independent node equations (max residual below 8.9e-16 V). At +12 V VREF-5/4/LO measure 4.635025/3.554828/0.019640 V, not the literal label values. Separate family-typical detector DC graph equation with 100k resistor and DC-open capacitor; explicit comparator input omitted. Seven of 11 raw-drive cases within the measured graph domain, four outside refused (−5, 0, 0.25, 11 V). 12 V low reference would require 0.1964 µA, outside 1–100 µA graph: no crossing inferred. The high/intermediate reference raw-voltage graph equations are 5.0948–5.1029 V and 4.0014–4.0095 V, graph-reading uncertainty only. No actual comparator threshold, LED level, power, diode dynamic behavior or physical equivalence claimed.

[Unloaded divider and bounded graph equations](../database/source-revision-audits/len-mixer2-reference-detector-263.json).

## Checkpoint 264

Actual original pinned TL074 macro parser refusal (undefined POLY, circuit not parsed despite zero command status). Separate exact linear-POLY translation for the four signal stages only with explicit open detector, ideal +/-12 V and diagnostic +/-15 V. 768 selected fixed basis cases, 32,256 actual AC probe observations. All 1,440 active path verdicts fail strict ideal 0.001 dB/0.05-degree gate (max 0.121744 dB / 7.64728 degrees). 2,976/3,168 idle verdicts pass. All 192 idle refusals are first raw/output from second channel input drivers with J4 normal connected; max 3.661e-6 V. Finite reverse normal-path coupling is not zero, unlike the ideal virtual-ground case. Original-model refusal and finite difference retained; no actual detector, power, full circuit or hardware claim.

[Actual translated finite open-detector signal receipt](../database/source-revision-audits/len-mixer2-vendor-open-264.json).

## Checkpoint 265

Disjoint normalized proper rational fits of the actual translated finite open-detector outputs, using both input groups explicitly patched. 48 cases, 2,208 AC observations, 13 training and 10 independent holdout frequencies. Measured 72 active paths: 48 direct, 12 normal forward and 12 normal reverse; 24 idle pass. Training magnitude normalization preserves small reverse paths. Stable holdout counts by order: 0/1 0/72; 1/2 48/72 (direct); 2/3 60/72 (direct/forward); 3/4 all 72/72 including reverse (max 6.79e-11 dB / 1.49e-9 degrees); 4/5 20/72; 5/6 0/72. Keep all higher-order rank/unstable and holdout failures; no refit or original full-device claim.

[Disjoint finite fit receipt](../database/source-revision-audits/len-mixer2-signal-fit-265.json).

## Checkpoint 266

Frozen complete stable order 3/4 two-output transfer population, no refit; 768 actual translated-vendor selected fixed jack/source states over eight new frequencies disjoint from both fit grids, 12,288 AC observations. Every 576 active and 960 idle output verdict passes (max 0.000172 dB / 0.00682 degrees; idle observed zero). Explicit finite reverse normal path retained and isolated when patched. This is finite signal scope for 16 of 64 input masks only; detector remains explicitly open, no native/physical certification.

[Frozen selected-mask finite holdout](../database/source-revision-audits/len-mixer2-fit-holdout-266.json).

## Checkpoint 267

Frozen complete 3/4 finite output fit replay of the complementary 48 fixed input masks, no refit. Actual 2,304 translated-vendor cases, 36,864 AC observations, all 1,728 active and 2,880 idle output verdicts pass (max 0.000165 dB / 0.00656 degrees). Combined with CP266, all 64 fixed input masks, 3,072 cases and 49,152 actual observations at the independent holdout frequencies. Still explicit open detector, no compiled or physical qualification.

[Frozen complementary finite masks receipt](../database/source-revision-audits/len-mixer2-fit-all-masks-267.json).

## Checkpoint 268

Actual joint six-input/two-output Vult JS and C++ signal approximation with two real second-order sections per frozen proper 3/4 path and measured RHP zeros preserved. Six independent basis inputs, 16 compiled configurations, both banks patched, 48 and 384 kHz. Each implementation at 48 kHz passes 360/672 nominal and 576/576 in-range mapped comparisons; 96 outside 40 kHz model coverage refused. At 384 kHz 600/864 nominal and 768/768 mapped pass, 96 outside refused. Max JS/native impulse difference 3.76e-6 V, not bit identity. At 384 kHz maximum nominal gain/phase errors 0.312 dB / 1.455 degrees; preserve nominal-frequency refusals and distinguish mapped response. Not actual causal oversampling, plugin, detector or physical qualification.

[Actual compiled joint signal and preserved refusals](../database/source-revision-audits/len-mixer2-discrete-268.json).

## Checkpoint 269

Independent actual nominal audio-band translated-vendor grid, seven new frequencies 75 Hz–20 kHz, 48 basis cases, 672 AC output observations. Frozen 3/4 fit ordinary frequency-map diagnostic at five mathematical internal rates (504 active comparisons each): 384 kHz 384 pass; 768 kHz 468; 1.536 MHz 480; 3.072 MHz 492; 6.144 MHz 504/504. Max nominal gain error decreases from 0.077626 to 0.000302 dB. 6.144 MHz is only a diagnostic 128x internal mapping, **not** a compiled real-time host, resampling or feasible-CPU claim. Lower-rate refusals and tiny reverse paths retained. Actual detector and hardware remain unqualified.

[Independent nominal mapping-rate receipt](../database/source-revision-audits/len-mixer2-rate-map-269.json).

## Checkpoint 270

Separate digital nominal-field correction: freeze the exact stable fourth-order analog-fit denominator in bilinear proxy and fit only real numerator coefficients to actual nominal training observations within the audio band. Original holdout and seven new independent actual AC frequencies (672 observations) are not used for fitting. At 48 kHz both order 3/4 and 4/4 candidates fail all 72 active path verdicts. At 384 kHz order 3/4 passes 60/72 previous and 48/72 independent; equal-degree 4/4 candidate passes all 72 on both grids (independent max 0.000466 dB / 0.001654 degrees). This is a separate stable-denominator digital compensation with possible direct feedthrough, not the original analog model or an actual compiled/causal host. Preserve all failure controls, no default/physical claim.

[Nominal-band digital-proxy candidate and independent heldout evidence](../database/source-revision-audits/len-mixer2-nominal-numerator-270.json).

## Checkpoint 271

Separate 4/4 digital nominal correction at 384 kHz, eight actual joint Vult JS and C++ compiled configurations, both banks patched, seven fresh nominal frequencies. JS 504/504 active and 168/168 idle pass; native 492/504 active, all 168 idle pass. All 12 native refusals concern low-frequency second-bank to first-output reverse normal (10 at 110 Hz; one at 460 Hz; one at 975 Hz). Max native error 0.001932 dB / 0.097379 degrees, JS max 0.000435 dB / 0.001527 degrees; max JS/native impulse difference 0.000178353 V. Equal-degree candidate therefore remains unqualified for full native precision. Stable frozen denominator preserved; no actual causal host, detector, power, plugin or physical claim.

[Actual compiled separate nominal correction and native refusals](../database/source-revision-audits/len-mixer2-nominal-discrete-271.json).

## Checkpoint 272

Recompile the identical eight 384 kHz joint Vult sources, with exact hexadecimal native capture plus the historical nine-digit decimal transport from the **same** float output. All CP271 decimal verdicts reproduce exactly (492/504 active pass, 168/168 idle). Exact binary32 sample transport passes 493/504 active and all idle: one historical 975 Hz refusal crosses the bound; the other eleven remain (max 0.001937 dB / 0.099755 degrees). Two diagnostic C++ copies widen scalar arithmetic without altering the section sequence: first retaining the exact compiled float literal values, then removing the float suffixes from the same emitted decimal literals. Both pass 504/504 active and 168/168 idle; max errors 0.000435 dB / 0.001527 degrees. This isolates float-state/arithmetic precision as necessary to explain the retained reverse-path refusals on this grid, not a need to refit the response; coefficient quantization still changes impulse samples. Peak float-vs-wide-float-literals difference 2.56e-5 V and wide-float-vs-wide-decimal 1.61e-4 V. The widened copies are diagnostic generated C++, not a standard Vult/native export, causal host, detector, plugin, or physical gate. Keep the historical 12 refusals intact.

[Exact transport and widened scalar diagnostic receipt](../database/source-revision-audits/len-mixer2-native-precision-272.json).

## Checkpoint 273

Separate explicit ordered two-word Vult state candidate on the three normal reverse paths only, with the same two-section frozen coefficients and no fit or gate change. Actual Vult JS and exact captured binary32 C++ at 384 kHz, eight fixed configurations and the CP271 grid: JS passes all 504 active and 168 idle; native only 485/504 active and all idle (19 reverse refusals, five gains and thirteen losses against CP272 exact binary32). Max native error 0.001906 dB / 0.180708 degrees. All unmodified basis-path traces are exact binary32 identical to the ordinary candidate in all eight configurations; no non-reverse path loss. Max JS/native impulse difference 0.000178355 V, final64 peak 4.85e-43 V. The two-word candidate is **refused**, not a replacement for either the original Vult or widened diagnostic. Next inspect the emitted ordered operations and compare separately with a stable signed-state/delta realization, or an explicit binary64 path. No actual host, detector, power, hardware or default qualification.

[Actual reverse-only two-word Vult refusal receipt](../database/source-revision-audits/len-mixer2-compensated-native-273.json).

## Checkpoint 274

Replay both identical widened CP272 diagnostic C++ variants with exact hexadecimal samples. The full double-capture verdicts reproduce exactly. Independently round **only the observed output samples** to their nearest binary32 (no state, source, coefficient, fit or reference change). Widened float-literal output: 504/504 active pass before rounding, 486/504 after; widened decimal-literal output: 504/504 before, 495/504 after. All 168 idle pass in each case. All 18 and nine new refusals are reverse normal paths; worst rounded gain/phase respectively 0.003306 dB/0.244399 degrees and 0.003511 dB/0.168274 degrees. Individual peak sample rounding is below 4.76e-7 V, but frequency-domain cancellation amplifies the effect on the tiny reverse transfer. CP272's widened diagnostic changes both internal arithmetic and output precision; this controlled observation shows ordinary nearest-binary32 terminal rounding alone can recreate refusals even with widened state. This is not a proof of an absolute lower bound for any other signal, error-feedback scheme or host. Preserve every historical refusal. Next evaluate exact signed spectral residual and a separately frozen observed output feedback policy, with no claim of physical or real-time host equivalence.

[Nearest-binary32 output-only precision diagnostic](../database/source-revision-audits/len-mixer2-output-floor-274.json).

## Checkpoint 275

Separate causal first-order scalar observation feedback on the *unchanged* binary64 diagnostic output traces (independent residual per output, reset per basis trace), without modifying circuit state or fitting. Same nearest-binary32 refusal controls reproduce exactly. Both feedback variants pass all 504 active and 168 idle comparisons on the frozen CP271 grid: max 0.000465 dB/0.001530 degrees (wide exact float literals), 0.000480 dB/0.001529 degrees (wide decimal literals). Peak sample errors grow to 8.97e-7/8.51e-7 V while the successive-residual identity closes within 8.89e-16 V, illustrating the tradeoff between spectral and instantaneous error. All feedback output samples remain binary32; exact reset, independent outputs and causal-prefix tests pass. This is an output-trace experiment, **not** a compiled feedback kernel or an actual oversampled host. Keep the prior 18/9 nearest-rounding and standard native/two-word refusals. Next compile the explicit widened-output feedback in a separate C++ host, verify sample identity and new independent stimuli before any broader qualification. No default, detector, plugin or physical claim.

[Causal output-only feedback diagnostic](../database/source-revision-audits/len-mixer2-output-feedback-275.json).

## Checkpoint 276

Actual compiled C++ joint six-input/two-output internal-rate implementation with independent double residual state per returned binary32 scalar; the same two widened generated-code variants and eight configurations. Exact hexadecimal capture replays all CP275 diagnostic double, scalar and residual samples identically (six basis inputs, 4,096 samples, two ports per variant; 786,432 scalar output observations across both variants and all configurations). All 504 active and 168 idle frequency verdicts per variant reproduce exactly and pass. Host code and generated source identities recorded, actual compiled reset deterministic. This is an explicit widened C++ diagnostic at 384 kHz, **not** ordinary Vult binary32, a resampled 48 kHz host or a plugin. No new fit or relaxed thresholds. Next test independent simultaneous input and output behavior, then actual causal interpolation/decimation if qualified; preserve all original refusals and detector-open boundary.

[Compiled joint widened-output feedback receipt](../database/source-revision-audits/len-mixer2-compiled-feedback-276.json).

## Checkpoint 277

Actual compiled six-input simultaneous disjoint two-tone synthetic AC deviations per input at the internal 384 kHz rate, twelve new coherent frequencies disjoint from nominal fitting and the prior compiled grid, both widened literal variants and all eight configurations. Independent translated-vendor AC of all six basis inputs; joint and six isolated compiled traces. Each variant passes 144 active and 48 idle comparisons in both wide and binary32 feedback outputs, for both joint and isolated stimuli. Worst joint scalar error 0.000588 dB / 0.002996 degrees, idle below 7.34e-11 V/unit. Wide joint-versus-sum peak 5.56e-17 V; scalar 4.48e-8 V, not exact superposition. Exact reset, 4,096-sample settling and 38,400-sample observation window; final scalar tail zero under this measurement. Not an actual 48 kHz interpolated/decimated host, music, switch/LED/power/detector, plugin or physical qualification. Next actual causal host with explicit boundaries, latency, phase-aligned and wire-relative verdicts, preserving earlier refusals.

[Independent simultaneous internal-rate feedback receipt](../database/source-revision-audits/len-mixer2-feedback-multitone-277.json).

## Checkpoint 278

Actual causal compiled six-input/two-output widened C++ diagnostic at 48 kHz, explicit 8x causal FIR interpolation/decimation of frozen 384 kHz four-over-four kernel. Both widened-literal variants, eight fixed configurations, six basis inputs and nine nominal frequencies (eight new plus 20 kHz control). Three output policies: wide, internal scalar feedback before decimation, external scalar feedback after decimation. **Every** policy and variant passes 648 active and 216 idle observations each for absolute delay-aligned and independent wire-relative comparisons. Max absolute error 0.000282 dB / 0.001656 degrees and wire-relative 0.000466 dB / 0.001656 degrees. Actual wire peak at 64 external samples; wide wire vs independent polyphase oracle <5.56e-16 V, internal feedback <1.40e-9 V, external scalar feedback <2.29e-8 V. First-driver reset exact per variant/policy/configuration; all wire basis and output identities exact; wide final64 below 2.57e-180 V, both scalar-policy tails zero in this test. This is an actual widened C++ experimental causal host, not ordinary Vult binary32, realtime/CPU, plugin, or whole physical device; original native and detector-open refusals remain. Next independent simultaneous 48 kHz band-limited signals and block partition state continuity before broader admission.

[Actual 8x causal widened C++ impulse host receipt](../database/source-revision-audits/len-mixer2-causal-wide-host-278.json).

## Checkpoint 279

Actual compiled 48 kHz causal eightfold widened host, 12 new coherent simultaneous synthetic tones across six independent inputs, eight configurations and both widened literal variants. Compare independent translated-vendor AC at every tone, joint and isolated input captures, absolute delay-aligned and wire-relative. Wide and internal-feedback policies pass every 144 active and 48 idle comparison in both modes and criteria. External scalar feedback after decimation passes every isolated comparison but simultaneous active falls to 132/144 absolute and 130/144 relative (float-literal), 133/144 both (decimal-literal); all 48 idle remain pass. Worst external simultaneous 0.005997 dB / 0.041109 degrees. Both wide literal variants and all three policies have exact joint reset and actual block partition capture (1/7/31/128/257 frame blocks vs whole). Wide joint/sum peak 2.92e-16 V, internal feedback 6.22e-10 V, external 9.78e-9 V. Thus do not qualify external binary32 scalar on simultaneous signals from impulse/solo success; passing internal-feedback policy retains binary64 decimator output and is not a binary32 plugin. Next examine explicit binary32 input and output boundaries and simultaneous spectral floor without retuning. No detector, whole circuit, plugin or physical gate change.

[Actual simultaneous 48 kHz and block-state receipt](../database/source-revision-audits/len-mixer2-causal-multitone-279.json).

## Checkpoint 280

Explicit nearest-binary32 input boundary on the identical simultaneous 48 kHz fixture and actual compiled causal host; the exact float inputs are widened without additional rounding. Input peak change 7.45e-9 V, other-input spectral leakage at intended tones up to 1.15e-10 V, normalized independent analog leakage up to 1.05e-9 V/unit. Raw joint wide/internal-feedback comparisons now pass only 122/144 active on both absolute and wire-relative criteria for both literal variants (all 48 idle pass); all isolated captures pass. A **separate** diagnostic subtracts the complex cross-input contributions computed from the actual measured analog basis and measured input coefficients. All 144 active and 48 idle wide/internal-feedback comparisons then pass, demonstrating contamination from finite input precision without refit, not ordinary raw input qualification. External scalar raw 127/129 of144 active (float literals) and 120/120 (widened decimals); leakage-corrected 130/130 and 128/127 respectively. External scalar remains refused. Joint partition/reset stays exact. This is a measured bound for this fixture, not a universal impossibility or a claim that an analog or binary32 plugin is equivalent. Preserve all raw and corrected observations and never subtract leakage in product output. No detector, full circuit or hardware claim.

[Actual binary32 input boundary and independent leakage diagnostic](../database/source-revision-audits/len-mixer2-binary32-boundary-280.json).
