# Len Popp Filter2 — pinned source review

Author's [Filter2 dual filter](https://github.com/Len42/Synth/tree/df2c9bce0b41f2facde5b948054e239a5dcf9d07/modules/Filter2)
describes two manually controlled state-variable filters, switchable
low/high/band-pass and channel-1 input normalled to channel 2. These
are author claims awaiting independent circuit review. Source CC BY 4.0;
no original native CAD/artwork redistributed.

## Checkpoint 353

Actual pinned root, PanelPower child, same-revision PCB/project and README;
all five exact Git blob SHA-1 identities match the previously registered
repository tree and pinned SHA-256. Native export two reachable sheets,
no reported diagnostic, 76 components, 56 nets and 238 unique declared
contacts all represented in literal XML inventory. Strict hierarchy
and board comparison both refuse "Missing or duplicate declared unit pins."
Six pinless components recorded separately (cable, physical hardware
or mounting holes as literally exported); 12 anonymous plated pads,
two explicitly non-plated mounting pads. No logical/physical source
completeness claim, no unrestricted imported or playable model. Do not
silently exclude missing/duplicate pins or waive original comparator refusal.

## Checkpoint 354

Actual same-revision original project DRC, KiCad 10.0.8 exit 5:
96 general warnings, 18 unconnected errors and 72 schematic parity
field warnings. Original ignored checks and 18 reported same-net
labels retained verbatim in receipt. No copper continuity certificate,
no project repair or waiver. Strict hierarchy/board comparator
refusal unchanged.

## Checkpoint 355

Separate literal unique-contact review of all 76 components and 238 contacts:
two exact TL074 state-variable channels, six pot packages (four dual-gang,
two rheostats), fixed gain/Q/frequency track contacts and original LOG labels
(not measured taper), 2.2 nF integrator capacitors, AC coupling/22 pF output
compensation, two NKK A24JP switches and original pin-3/5 bridge note,
channel-2 input J103.TN normal to IN-1, 17 mating contacts, power rails.
No repeated numbered unit declaration; six pinless components explicitly
recorded. H102/H104 each has one actual anonymous non-plated mounting
hole with no assigned net; no general importer waiver or board certification.
All seven altered contact controls refused. Actual switch connection
table still requires manufacturer and footprint review.

## Checkpoint 356

Exact [NKK A24JP](https://www.nkkswitches.com/products/toggle-switches/a-series/a24jp)
ON-ON-ON switch. Official [A-series datasheet page A7](https://www.nkkswitches.com/pdf/Atoggles.pdf#page=4)
visually reviewed through web rendering (direct local PDF retrieval returned
HTTP 403; no PDF byte hash invented). Manufacturer contact pairs up 2–3
and 5–6, center 2–3 and 5–4, down 2–1 and 5–4; external 3–5 bridge required.
Exact board custom footprint declares the two physical bridge holes and
one F.Cu custom anchor with the same literal pad number 3/net; original
schematic explicitly notes the bridge. Derived **fixed diagnostic** modes
with intended bridge are HP/BP/LP; missing or incorrect bridge controls
differ. No actual copper continuity, switch transient, orientation or
hardware qualification, original board/DRC refusal retained.

## Checkpoint 357

Exact fixed single-channel ideal state-variable diagnostic, manually derived
complex nodal equations including input/output AC coupling, both gain
tracks, Q rheostat, loaded frequency-pot tracks and post-51 Ω output
feedback / 22 pF branch. Actual ngspice 192 fixed cases across two
independently patched channels, HP/BP/LP, two electrical fractions
per gain/Q/frequency, two source and load conditions; seven frequencies
and seven probes, 9,408 actual complex comparisons. All cases pass
independent ideal equation, max 1.59e-7 V against 1e-5 V gate. The
first authored bench was rejected because KiCad 1M means megohm whereas
SPICE M means milli; corrected to explicit 1meg, retained incorrect unit as
actual negative control alongside mode and frequency mutations. All
three controls refused. Equal ganged resistance fractions are a fixed
diagnostic, not actual shaft taper. Intended bridge, finite op-amp,
input normal coupling, PCB and hardware remain unqualified.

## Checkpoint 358

Actual finite TL074 six isolated amplifier macro instances per independent
channel, original execution refused; separate exact reviewed linear-POLY
algebraic translation, fixed +/−12 V nominal and +/−15 V diagnostic ideal
rails. 384 fixed configurations, eight new disjoint frequencies and seven
observation nodes, 21,504 actual complex AC observations. Unchanged ideal
0.001 dB / 0.05-degree gate passes 5,920, retains 15,584 refusals.
Per-node passes of 3,072: buffer 1,536; filter-in 3,072; Q node 576;
HP 0; BP 0; LP 576; output 160. Largest output error 0.067680 dB /
3.13703 degrees. This is finite translated-model reference data for
later independent fitting, not ideal equivalence or completed DSP;
original vendor, actual switch, pot, package, normal coupling, PCB and
physical gates remain.

## Checkpoint 359

Actual joint two-channel ideal fixed signal diagnostic covers all four input
jack masks, two separate drivers, three paired mode/resistance settings
and two source/load conditions, seven independent frequencies and fourteen
nodes: 48 cases, 4,704 complex observations. Independent equation derives
parallel identical AC input impedances when J103.TN is normalled to IN-1,
rather than duplicating output or substituting mono. All 48 cases pass
unchanged 1e-5 V gate (max 1.07e-7 V), wrong-normal substitution rejected
(error 0.978 V). Ideal fixed bridge/contact/rail only; finite model,
actual potentiometer, source/PCB/copper and physical remain unqualified.

## Checkpoint 360

Actual joint translated TL074 fixed dual-channel signal reference with
twelve isolated amplifier instances at ideal +/−12 V nominal and +/−15 V
diagnostic rails, exact input normal coupling. Original macro execution
refused. 96 cases ×7 new frequencies ×14 nodes = 9,408 actual complex
observations. Against independent ideal equation, 876/2,940 active
observations pass; all 2,064 active refusals retained (maximum 0.234587
dB / 3.12537 degrees). All 6,468 idle observations pass with observed
zero in this isolated AC model, not real hardware crosstalk. Actual
ganged taper/bridge, op-amp package/loading, supply and hardware
remain separate. These actual translated-model vectors can support
independent fitted signal study but are not completed DSP qualification.

## Checkpoint 361

Independent translated finite output fit for 24 exact fixed single-channel
conditions: nominal ±12 V, gain fraction .25, source 1 kΩ, load 100 kΩ,
two frequency/Q resistance fractions and HP/BP/LP in both channels.
18 actual training and 17 disjoint actual holdout frequencies, column
normalization using training data only, six preselected proper orders.
Passes by order 2/3, 3/4, 4/5, 5/6, 6/7, 7/8: 0, 4, 12, 24, 12, 0.
Rank-deficient/unstable and held-out failures retained. Fixed stable 5/6 is
first universally passing candidate, max 4.96e-7 dB / 7.42e-5 degrees on
the disjoint grid. Frozen coefficients require a new independent holdout
and actual compiled/causal tests; no default or physical qualification.

## Checkpoint 362

Freeze exact CP361 5/6 stable candidate receipt and evaluate nine new
independently measured translated finite output frequencies, disjoint from
both original grids. All 24 fixed conditions pass without refit, max
1.153e-6 dB / 0.000132863 degrees. No expansion of selected fixed
source/load/gain/rail/mode boundaries. Still analog fitted transfer,
not compiled DSP or actual switch/board/hardware qualification.

## Checkpoint 363

Mathematical bilinear mapping of frozen 5/6 coefficients, stable three
second-order sections using root conjugate pairing and no zero
cancellation. At 48/192/384 kHz every mapped response matches the
corresponding analog fitted response (24/24, max relative 2.11e-9).
Against actual nominal CP362 observations, 0/0/4 of 24 pass unchanged
limits, with 20 retained failures even at 384 kHz (max 0.136645 dB /
0.173717 degrees). No compiled execution or causal host claim; mapped
frequency agreement is not nominal analog equivalence.

## Checkpoint 364

Circuit-independent relative frequency-warp minimax scale across 0–20 kHz,
no fitting to response. Frozen actual CP362 comparison at internal rates
384/768 kHz, 1.536/3.072/6.144 MHz: ordinary passes 4,4,8,8,24;
relative minimax passes 0,0,0,12,24. Lower-rate losses/refusals explicitly
retained. At 6.144 MHz mathematical ordinary max 0.000531152 dB /
0.000677464 degrees; relative minimax max 0.000334018 dB / 0.002317
degrees. Neither choice proves actual oversampling, latency or CPU;
mathematical feasibility only. Investigate direct discrete fitting before
increasing real host rate or changing default.

## Checkpoint 365

Direct nominal-frequency digital fitting experiment using a stable bilinear
coordinate basis, actual CP361 training samples and two exact independent
holdout grids without refit. 576 trials (24 conditions ×4 rates ×6 proper
orders). No rate/order combination below 384 kHz passes both holdouts;
at 384 kHz only 4/5 and 5/6 each pass four low-pass conditions (frequency
fraction .8, both Q fractions and both channels). Remaining trials
refused, not silently substituted. Selected 5/6 nominal fit has worst
1.154e-6 dB / 0.000133 degrees across these four conditions on second
holdout; no actual compiled execution, causal host, or full device claim.

## Checkpoint 366

Actual compiled Vult JS/native causal 48 kHz/8x host for the four previously
selected low-pass profiles, arranged in two independent patched-input
two-channel configurations (frequency fraction .8, both Q choices).
New simultaneous 230/18,730 and 670/16,330 Hz tones, 12,000 settle and
4,800 coherent samples; independent actual joint translated AC reference,
64 sample aligned delay, exact repeat/partition. Both implementations
8/8 active pass (JS max 0.000266176 dB/0.000303195 degrees; native
0.000258439 dB/0.00114532 degrees). **Only 4/8 idle pass in each;**
four low-frequency idle refusals retained, JS peak 6.84e-8 V/unit,
native 7.32e-8 V/unit versus 1e-8 limit. The actual idle residual is
not yet attributed to settling, leakage or other cause; do not admit
these as qualified whole profiles. Next isolate settle/window effects
without moving original threshold or selecting away refusals.

## Checkpoint 367

Exact same causal candidates and compiler identities, original tones,
coherent window and thresholds. Extended settling from original 12,000
to 24,000 and 48,000 external samples: all active comparisons still pass.
At 24,000 JS idle 8/8 (max 5.63e-9), native 7/8 (1.1124e-8);
at 48,000 both idle 8/8, JS 3.81e-11/native 7.60e-9 V/unit.
Observed residual reduction is consistent with settling sensitivity;
original shorter-window four idle refusals and 24,000 native refusal
stay recorded. This is same-stimulus diagnostic, not independent
new waveform qualification or actual hardware. A new held-out waveform
with fixed 48,000 predeclared settle remains necessary.

## Checkpoint 368

Fresh disjoint 330/17,370 and 910/15,190 Hz simultaneous stimuli,
fixed 48,000-sample settling and 4,800-sample coherent window,
unchanged exact candidate/compiler and original limits. Both JS and
native pass all 8 active and 8 idle observations. Worst active
0.000237193 dB and 0.000584163 degrees across both; worst idle
5.462e-9 V/unit. All original short-settle refusals remain recorded.
Receipt SHA256 ac4a2fdb6d8d6c0c99fb1eadd1e1ad3e1b45f70e7e3144de1c3440e59b25fc4f.
Limited to two independently patched fixed low-pass configurations
with the translated model, gain/boundary/rail as above. Not evidence
for moving controls, arbitrary waveforms, complete device or hardware.

## Checkpoint 369

Freeze only the two exact low-pass source/harness identities that were
observed at the original and extended settling conditions. The fail-closed
source bank pins the original DRC and mathematical fit receipts, all
three causal receipts, complete independent input/output tone coverage,
exact original host identities, extended settling passes and fresh
holdout passes. All eight short-settle implementation refusals remain.
Source, harness and population mutations refuse. This is an exact
source identity gate, not a new signal measurement, dynamic control
qualification, export activation, or physical claim.

## Checkpoint 370

Actual native original-compiler exact trace witnesses for both frozen
profiles: two separate basis inputs, independent idle output exactly
zero, 64-sample summed-wire harness delay, repeat and 4,096-frame dyadic
two-input response. Witness SHA256
fe779b16b20418179d681cdbfa5cc4180632f3d2052655e2c2cbbfbeabec18e4.
An alternate compiler may pass only if its exact generated source/header/
harness identities and all actual numeric trace hashes match, with its
compiler identity disclosed separately. Changed source or wrong profile
refuses. Trace identity is not an analog comparison or startup fidelity
claim; the short-settle refusals, original model and PCB limitations remain.

## Checkpoint 371

Actual independent ngspice translated finite transient, not AC-derived:
different simultaneous raised-cosine 730/2,110 Hz bursts, 2,048 samples
at 48 kHz, both explicit input voltages verified at PWL knots. Exact
native compiler witness and Vult JS candidate, alignment by 64 samples.
The translated analog reference starts at -26.870846 microvolts on both
outputs, unlike the zero-state DSP. Worst raw peak difference is
31.824630 microvolts; worst baseline-subtracted difference is
4.960730 microvolts. Retain both metrics; do not erase DC or declare
startup/transient equivalence. The PWL analog reconstruction and DSP
FIR are different, so the remaining discrepancy cannot be attributed
solely to the fitted transfer or finite model. Next measure the same
burst through an explicitly FIR-matched analog sample boundary.

## Checkpoint 373

Repeated the exact CP371 two-input waveform and candidate traces.
Actual translated ngspice transient at 384 kHz PWL knots of the exact
causal FIR-interpolated input, followed by the same causal decimation
filter. The analog DC operating point is retained as constant prehistory;
independently report the baseline-subtracted perturbation. Both original
DSP output hashes are unchanged in each profile. Worst AC perturbation
peak difference fell from 4.96073 microvolts to 0.07870 microvolts, while
raw peak difference remains 26.94763 microvolts. This strongly implicates
reconstruction boundary differences in the prior AC residual, not a
physical circuit offset correction. Continuous PWL is still not an exact
band-limited analog reconstruction; zero-state DSP and translated model
offset differ. No transient, short-settle or whole-device qualification.
