# Len Popp Dual Attenuverter: original native source intake

[Pinned original project](https://github.com/Len42/Synth/tree/df2c9bce0b41f2facde5b948054e239a5dcf9d07/modules/Attenuverter), Len Popp CC BY 4.0 per original README. Two gain and offset channels with source-normalled inputs and output mixing. Review lane; no original CAD or artwork redistributed.

## Checkpoint 227

Exact two-sheet native KiCad hierarchy exported without diagnostic; 47 components, 32 nets, 160/160 declared unit contacts represented; A1 explicitly pinless. Original PCB comparison refuses 10 anonymous unassigned plated pads on RV1-RV4 and U3/U4. Do not infer their electrical/mechanical meaning or modify original. Logical source coverage only; no full source certification, playable model, or physical equivalence.

[Observed receipt](../database/source-revision-audits/len-attenuverter-intake-227.json).

## Checkpoint 228

Exact four-file original DRC exit 5: 93 general issues (92 warnings and one starved thermal error), 18 unconnected errors, 74 schematic parity warnings (4 extra footprint, 42 field, 28 net). Original anonymous plated pad refusal remains unwaived. No copper continuity, fabrication or physical qualification.

[Observed DRC receipt](../database/source-revision-audits/len-new-source-drc-228.json).

## Checkpoint 229

Full declared source contact ledger 47/160; four literal 100 kΩ pots, J1 normal +5VREF, J3 normal IN1, J2 normal OUT1-NORMAL into R13, J4 normal intentionally unconnected. U3/U4 exact LM4040BIZ-5.0/NOPB, pot vendor field only RD901F-*. Both mating connector pairs agree on 18 numbered contacts. Three copied XML contact mutations (input normal, offset wiper, mating pin) refused. No numerical reference regulation, switch dynamics, DSP or physical qualification.

[Observed ledger](../database/source-revision-audits/len-attenuverter-topology-229.json).

## Checkpoint 230

Exact original signal resistor and TL074 pin identities checked. Fixed ideal +/-5 V references, zero-ohm external input, 100 kΩ bench loads, 8 static jack masks, 3 pairs of gain pot resistance fractions and 2 basis drivers: 48/48 actual isolated ngspice AC cases, 672 output observations compared to independent analytic ideal transfer (maximum complex error 2.17e-7 V). The original finite TL074, LM4040, LED, pot tolerance/taper, switch dynamics, board and physical behavior remain unqualified.

[Observed ideal signal receipt](../database/source-revision-audits/len-attenuverter-ideal-signal-230.json).

## Checkpoint 231

Separate 24 actual isolated ideal DC points, 192 node voltages, original 200 kΩ offset-wiper loading included, explicit ideal +/-5 V references and eight fixed normal masks. All match analytic transfer within 1.28e-6 V (2e-6 V gate); five ideal raw-output predictions exceed nominal +/-12 V and are explicitly flagged, not clipping or usable operating range. Actual reference, TL074 and physical behavior remain unqualified.

[Observed ideal DC receipt](../database/source-revision-audits/len-attenuverter-ideal-dc-231.json).

## Checkpoint 232

Pinned TL074 single-op-amp vendor macro original execution refused; separate exact two-linear-POLY algebraic translation tested five signal amplifiers with ideal references at +/-12 and diagnostic +/-15 V. 96 basis cases and 1,344 AC output observations: all 66 active outputs fail fixed ideal 0.001 dB/0.05-degree gate (max 0.02101 dB, 11.279 degrees); 126 idle outputs meet 1e-8 V, max 8.89e-11 V. Finite macro difference is preserved; no physical or whole-device qualification.

[Translated vendor signal receipt](../database/source-revision-audits/len-attenuverter-vendor-signal-232.json).

## Checkpoint 233

Disjoint 9 training/8 heldout frequency grids on actual translated TL074 basis responses with both inputs patched and both output normals, 816 measured AC outputs, 30 direct/cross active and 18 idle bases. Fixed 0/1 fit passes 0/30, stable 1/2 and 2/3 each pass 30/30, 3/4 passes 6 with 24 rank-deficient refusals retained. Idle peak <8.89e-11 V. Analog fit only, no generated DSP or physical claim.

[Disjoint signal-fit receipt](../database/source-revision-audits/len-attenuverter-signal-fit-233.json).

## Checkpoint 234

Frozen simplest passing 1/2 direct/cross basis fit (no refit) measured against independent new 8 frequency points and all 8 input/output normal masks, 96 basis cases, 1,536 actual translated-vendor AC observations. All 192 active/idle output verdicts pass (66 active, 126 idle); max 7.10e-6 dB / 2.30e-6 degrees, idle <7.18e-11 V. Ideal references and fixed contacts only, not a compiled or physical device.

[Frozen normal-mask holdout receipt](../database/source-revision-audits/len-attenuverter-mask-holdout-234.json).

## Checkpoint 235

Actual Vult JS/native 48 compiled rate/rail/gain/output-normal combinations, 8,192 sample impulses. 1,440 nominal observations, 1,134/1,440 pass each implementation; 1,200/1,200 bilinear-mapped within frequency coverage pass, 240 mapped beyond 40 kHz refused (plus explicit Nyquist exclusions). Max JS/native impulse difference 2.32e-6 V retained, not bit-identical. Stable separate biquads preserve non-minimum-phase zeros. AC-deviation kernels only, both inputs patched in this measurement; no DC reference, plugin, dynamic switches or physical qualification.

[Compiled discrete receipt](../database/source-revision-audits/len-attenuverter-discrete-235.json).

## Checkpoint 236

Exact manufacturer LM4040-NB5P0 unencrypted transient model SNOM508 and official LM4040-N datasheet for original LM4040BIZ-5.0/NOPB. Pin functions TO-92 physical 1 float/anode, 2 cathode, 3 anode; original custom PCB labels anonymous/1/2 and flat-side geometry consistent with intended correspondence, not verified assembly. Both original electrical-model attempts (native ngspice and explicit PSpice compatibility) refused unsupported IF; no operating point invented. Original 10 anonymous pad comparator refusal retained.

[Official reference/model and board receipt](../database/source-revision-audits/len-attenuverter-reference-236.json).

## Checkpoint 237

Separate manufacturer model diagnostic substitutes only the exact R_R19 IF branch at each declared TOL corner (-1/0/+1); native and explicit ps compatibility attempted at six bench currents (36 trials). All refused secondary capacitor TC syntax; no voltage/current result invented. Original and translated-corner refusal retained.

[Fixed-corner refusal receipt](../database/source-revision-audits/len-attenuverter-reference-corner-237.json).

## Checkpoint 238

Separate fixed-25 C diagnostic selects exact original IF resistance and removes only five exact zero capacitor TC annotations. 18/18 actual DC points observed; only 11/18 consistent with datasheet initial and pulse-regulation screens (DC vs pulse is not identical). TOL=-1 initial 100 µA result 4.98365 V is outside B-grade +/-10 mV; TOL=-1 and 0 at 10 mA give pathological >1,000 V model solutions and are refused. TOL=0 100 µA–3 mA diagnostic points consistent, no claim original model or actual source reference qualified.

[Fixed-temperature diagnostic receipt](../database/source-revision-audits/len-attenuverter-reference-fixed-temp-238.json).

## Checkpoint 239

Literal 4.7 kΩ reference feeds, two fixed-temperature normalized reference instances and two original 100 kΩ offset pots loaded by ideal 200 kΩ summing resistors. All 24 isolated operating-point attempts (four resistance-fraction pairs, +/-12 and diagnostic +/-15 V, three TOL corners) reached the preset 5 s timeout. Zero observed voltages or currents, no KCL verdict; no input-normal loading or original reference qualification. Timeouts are limits of this experiment, not proof there is no solution.

[Loaded reference refusal receipt](../database/source-revision-audits/len-attenuverter-reference-loaded-239.json).

## Checkpoint 240

Actual causal JS/native 48 kHz host with 8x interpolation, compiled signal kernel and decimation, all 48 fixed rail/gain/normal combinations, 96 basis inputs and 1,536 frequency/output observations. Each implementation passes 526/528 active observations against the original 0.001 dB/0.05-degree limit in both absolute delay-aligned and wire-relative comparisons. Two retained phase refusals at 20 kHz (max 0.050881 degrees) are mask [true,false,false], fractions [0.1,0.9], driver 1 to output 2, both rails. All 1,008 idle observations pass. Actual independent wire latency 64 samples, JS partition difference zero, max JS/native impulse error 7.09e-8 V, not bit identity. Fixed ideal reference and AC-deviation signal path only; no reference/DC/LED/dynamic contact or plugin/hardware qualification.

[Actual causal-host receipt](../database/source-revision-audits/len-attenuverter-causal-host-240.json).

## Checkpoint 241

Frozen actual complex decomposition of the two retained 20 kHz host phase refusals plus 1 and 15 kHz passing controls, both rails. 20 kHz nominal maps to 20180.419 Hz; native measured analog mapped/nominal phase difference -0.05087947 degrees, frozen analog-fit contribution -0.000000771 degrees, remaining host/arithmetic +0.000001173 degrees. Multiplicative complex product closes within 1e-14. Four controls pass and both original refusals remain in each implementation. Frequency mapping dominates these two specific residuals; the remaining term combines actual host filtering and arithmetic, not a separate aliasing measurement. No refit, threshold shift, whole-device claim, or hardware measurement.

[Complex residual receipt](../database/source-revision-audits/len-attenuverter-host-residual-241.json).

## Checkpoint 242

Circuit-independent minimax frequency-warp scale 0.9932857389370564 from equal opposite extrema of frequency mapping error across 0..20 kHz at 384 kHz internal rate: +/-44.923 Hz versus ordinary upper error 180.419 Hz. No optimized circuit response or changed fit/threshold. All 96 fixed basis cases compared frozen rational prediction to actual nominal translated-vendor AC at eight new holdout and three control frequencies, 2,112 observations. Ordinary passes 2,110/2,112; candidate prediction 2,112/2,112 (all 1,536 holdout observations pass both; no lost cases). Candidate max active 0.00002173 dB/0.01267 degrees. This is an analog-fit mapping diagnostic, not a compiled or resampled candidate; the two original actual host refusals remain in their receipt.

[Independent frequency-mapping candidate receipt](../database/source-revision-audits/len-attenuverter-mapping-242.json).

## Checkpoint 243

Separate opt-in minimax_20k_8x mapping at 384 kHz internal rate, 48 kHz external. Stable poles and nonminimum-phase zero retained; 48 prior ordinary generated-source identities unchanged. Actual causal candidate host compiled in Vult JS/native for all 48 combinations and both basis drivers at 14 frequencies (eight original, six new holdout). All 924 active observations pass both absolute delay-aligned and wire-relative criteria in each implementation; all 1,764 idle observations pass. Max absolute error 0.0003661 dB/0.012675 degrees, max wire-relative 0.0000218 dB/0.012675 degrees, measured wire delay 64 samples, JS partition difference zero, peak JS/native impulse difference 3.60e-8 V (not bit identity). Original ordinary 8x host refusals remain recorded. No default migration, plugin, DC/reference/LED/dynamic contacts, or physical qualification.

[Compiled minimax causal-host receipt](../database/source-revision-audits/len-attenuverter-minimax-host-243.json).

## Checkpoint 314

Freeze exact emitted Vult source texts and causal native harness for all 48 observed
CP243 minimax fixed rail/normal/gain profiles, preserving original source and compiler
identities, all 924 active and 1,764 idle verdicts and the 64-sample latency. Four
original fit, mask, mapping and host receipts are pinned by SHA-256; verify every
per-profile driver/output/frequency row and both absolute/wire-relative criteria.
The frozen verification mode does not regenerate coefficients on a different
numerical platform. No new compiled execution, reference/offset DC, dynamic switch,
original model or physical qualification is claimed.

[Frozen fixed-source receipt](../database/source-revision-audits/len-attenuverter-scoped-sources-314.json).

## Checkpoint 315

Original pinned Debian GCC 14.2.0 and exact generated C++/header/source/harness
identities were reproduced for all 48 profiles. Actual native traces capture
both 2,048-frame basis outputs/wire responses and a two-channel dyadic simultaneous
input/output, with repeat-exact output and 64-sample wire peak. Disconnected inputs
produce zero; the wire diagnostic remains separate. An alternate compiler must
match every non-compiler generated identity and all exact trace hashes, with its
actual compiler identified separately. This is an original-compiler observation
and a fail-closed alternate gate, not proof of a different compiler yet.
No new vendor-reference or physical qualification.

[Exact native trace witness](../database/source-revision-audits/len-attenuverter-scoped-portability-315.json).

## Checkpoint 316

Independent simultaneous two-input bounded multitone excitation (340/19,730 Hz
and 1,230/15,770 Hz), 48 kHz causal 8x host, 4,096 settle samples and 4,800 coherent
measurement samples. Actual independent translated TL074 AC observations use
the pinned source and model; all 48 fixed profiles use exact native trace witness
and repeat-exact output. Original 0.001 dB / 0.05 degree and 1e-8 V/unit gates
unchanged: 132/132 active and 252/252 idle observations pass. Max active error
0.000530743 dB / 0.0111473 degrees, idle 5.37468e-9 V/unit.
Fixed AC-deviation paths only: no DC reference, actual vendor reference,
dynamic switch/pot, PCB, plugin or physical qualification.

[Actual simultaneous receipt](../database/source-revision-audits/len-attenuverter-scoped-simultaneous-316.json).

## Checkpoint 317

Explicit opt-in native source/host export for the 48 exact qualified fixed signal
profiles, e.g. `python scripts/export_scoped_attenuverter.py --rail 12 --jacks 1 1 0 --gain-fractions 0.1 0.9 --out build/attenuverter-reference`.
The fixed J1/J3/J2 order is explicit; 0 means unpatched. An unpatched J2 observes
the normalled output-1 node, not a separate 100 kΩ external load, and input voltages
are AC deviations. Receipt identity, actual selected compiler trace witness and
the complete simultaneous gate are required before an atomic new bundle appears.
The manifest retains all reference/DC and whole-device limitations and exact file
hashes. No default migration, plugin, arbitrary waveform or hardware claim.

## Checkpoint 318

Bounded explicit two-input 48 kHz CSV local runner, with exact `in1,in2` header,
maximum 65,536 frames/8 MiB, ±0.1 V AC deviations, no mixing, resampling or inferred
offset, and two complete output columns retaining 64-sample latency.
Actual compiler and profile witnesses checked each run, report includes file hashes,
fixed jack states and missing output load (not numerical zero). Invalid input
cannot create partial output. Test with disconnected J3 verifies actual input-2
excitation yields exact zero while its disconnected path stays disconnected.
Arbitrary input waveform itself is not separately certified.

## Checkpoint 319

A separate actual CSV runner holdout uses new independent 420/19,830 Hz and
1,780/14,970 Hz tones at a bounded 0.04 V combined peak, 4,096 settling samples,
4,800 coherent samples and 512 zero tail. Across all 48 fixed profiles, every
file input/output hash and actual host identity is recorded; output retains two
columns and 64 samples of latency. All 132 active and 252 idle observations
meet unchanged gates; worst 0.000492765 dB / 0.0117045 degrees and
2.17646e-9 V/unit idle. This validates the actual bounded file runner at these
independent stimuli, not arbitrary input, DC offset, original reference,
PCB, plugin or physical equivalence.

[Actual CSV runner holdout](../database/source-revision-audits/len-attenuverter-scoped-runner-319.json).

## Checkpoint 320

A deterministic single source-only ZIP packages the 48 exact fixed configurations
of this one Attenuverter circuit. Each has its source path, original compiler
identity, exact trace witness, and independently observed CSV-runner verdicts.
The aggregate archive contains the causal host source and no executable, and
manual compilation alone does not confer execution admission. Idle-only
profiles report null active gain/phase errors, not invented zero measurements.
The output-1 normal observation retains null external load when J2 is unpatched.
The whole original device and physical circuit remain unqualified.

## Checkpoint 321

Generate the exact 48-choice offline inventory and a single 48-source ZIP in
the web package, with archive SHA-256 and size bound to the inventory. The
mandatory fast Studio check reproduces and verifies both assets from pinned
receipts. No compiler or executable is needed for the static source download.

## Checkpoint 322

Separate Studio reference page for the 48 fixed conditions, on HTTP root and
prefixed service mount as well as standalone static files. Explicit selectors
for rail, J1/J3/J2 and gain resistance fractions show per-choice runner evidence,
idle-only null gain/phase and the exact trusted local commands. Read-only
HTTP download routes verify exact static inventory/archive hashes and fail
closed when bytes differ. No live audio or browser numerical runner yet.
Node inventory validation and actual HTTP routing/tamper tests pass; real
browser interaction remains a separate gate.

## Checkpoint 323

Compile all 48 exact frozen Vult signal sources to static JavaScript factories,
using the original exact causal FIR literals, and implement a fixed two-input /
two-output 8x numerical runtime at 48 kHz. No runtime evaluation or network
source, no real-time audio claim. Actual Node checks exercise every fixed
condition with basis/wire, disconnected inputs, reset and arbitrary block
partition; measured wire peak at 64 samples. Unknown profiles, malformed or
out-of-bound inputs and incomplete block cover are refused. A separate
independent numerical oracle and analog holdout are required before exposing
the runtime in Studio.

## Checkpoint 324

Independent earlier causal JS interpolation/decimation oracle (Python polyphase
and separately compiled Vult JS) compared to the new fixed browser-compatible
runtime on 512 dyadic two-input samples for every one of the 48 conditions.
Both output channels agree within 1e-12 V throughout. This is independent
implementation agreement, not new analog or physical qualification.

## Checkpoint 325

Actual static browser-compatible JS runtime evaluated at new disjoint simultaneous
570/19,130 Hz and 1,930/16,870 Hz tones against independently measured nominal
translated TL074 AC for all 48 fixed conditions. All 132 active and 252 idle
observations pass unchanged limits; max error 0.000361329 dB / 0.00796373 degrees,
idle 1.56409e-11 V/unit. Exact repeat and partition, actual compiled JS identity,
48 kHz/8x, 64-sample latency. Node execution, not actual live audio or browser
device validation. No expanded voltage range, DC, original reference, PCB,
plugin or physical qualification.

[Independent actual JS holdout](../database/source-revision-audits/len-attenuverter-scoped-js-runtime-325.json).

## Checkpoint 326

Bounded local numerical data helper for two or six fixed voltage channels.
A 9,600-frame deterministic independent two-channel synthetic example uses
two separate tones per channel; strict plain ASCII CSV roundtrips exact
numeric values including signed zero. It requires explicit 48 kHz, refuses
all out-of-bound/malformed or mixed-channel data, summarizes two actual
output peaks/RMS and exports all samples with 64-sample delay retained.
Actual fixed runtime tests include active and idle-only zero-output cases.
No audio playback, input capture, normalization or network request.

## Checkpoint 327

Generate per-choice local static-runtime evidence from exact CP325 receipt:
source and Vult JavaScript identities, active/idle counts, separate finite
errors or null for idle-only cases. Browser selector validation binds each
fixed runtime factory to its exact observed profile and unchanged limits,
refusing changed identity, missing evidence, invented idle-only gain or a
hardware claim. The mandatory fast Studio check verifies generated evidence.

## Checkpoint 328

Expose the qualified local numerical runtime on the separate fixed-reference page.
Download/run the two-channel bounded synthetic fixture or strictly parse an
explicit 48 kHz local CSV, then report two peak/RMS values and download all
two-output samples retaining the 64-sample delay. Profile, file or confirmation
changes invalidate old and pending results. An unavailable numerical runtime
leaves the source-only reference available without substitution. Static runtime
assets are HTTP byte-hash gated. Node actual runtime, VM stale-file/refusal
recovery, and both HTTP mounts with tamper refusal passed. Real Chromium
interaction remains a separate gate; no capture, audio playback or physical claim.

## Checkpoint 329

Mandatory actual Chromium gate for the separate Attenuverter numerical page
at HTTP root, prefixed mount and standalone file (390 and 1,000 px).
Checks source-only ZIP hash, actual example/selected-file equality, idle-only
topology, output invalidation and invalid-input recovery, no outbound HTTP
after loading, no audio context/capture, responsive width and no page errors.
Fast Studio checks pass locally; the actual Chromium binary is unavailable
locally, so this new browser gate remains pending a future exact CI run.
