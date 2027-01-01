# BMC077 Parallel DAC — source boundary

The original BMC77 project page and five-page build document (case-sensitive `Documentation.pdf`) are pinned. The source describes a six-bit parallel CD4050 buffer, 100 kΩ/200 kΩ R/2R ladder and TL072 noninverting gain trim. Six bits represent codes 0–63. With ideal forced 0/5 V buffer levels, an ideal unamplified LSB would be 5/64 V and full code 63 would give 4.921875 V, not 5 V. The author's calibration target is approximately 0.0834 V (one twelfth of a volt); no fitted trim or actual accuracy is assumed. The prose references the 100 kΩ ground feedback resistor as connected to op-amp pin 7; the original drawing connects it to pin 2 and shows the other section's pin 7 as an unwired output stub. Both are retained.

Raster graph/convert requests return HTTP 422; page-3 visual review HTTP 200 needs review is not a native electrical graph. The original board artwork omits ground fill and electrical continuity cannot be inferred. See `database/source-revision-audits/bmc077-intake-1154.json`.

## Original visible ladder and pin roles

Twenty-two fixed resistors, five capacitors, six diode directions, seven functional jack footprints, ten numbered power-header roles, fourteen drawn CD4050 contacts and all eight TL072 pin appearances reconcile with source/BOM counts. Six 200 kΩ bit branches, five 100 kΩ ladder links and the terminal 200 kΩ shunt remain explicit. The 100 kΩ trim wiper is visibly strapped to the output-side end; its other end reaches the inverting pin 2 and 100 kΩ to ground. CD4050 pins 13/16 are not drawn and TL072 pin 7 is a visible unwired stub, not native no-connect proof. Prose references pin 7 for the ground resistor; the drawing references pin 2. Native board and omitted ground plane remain unqualified. See `database/source-revision-audits/bmc077-visible-roles-1155.json`.

## All 64 original ladder codes

The six 200 kΩ branches, five 100 kΩ links and terminal 200 kΩ shunt were evaluated directly in ngspice for every code 0–63, three imposed high levels (4.75, 5 and 5.25 V) and unloaded/1 MΩ imposed receiver boundaries. All 384/384 matches pass the independent ideal 6-bit expression with 100 kΩ Thevenin resistance (worst 1.78e-15 V); all six sweeps are strictly monotonic. At forced 5 V and no load, code 63 is 4.921875 V and LSB 0.078125 V; with 1 MΩ it is about 4.47443 V and 0.07102 V. This is exact for the bounded ideal resistor/forced-source circuit only, not actual CD4050 output impedance, resistor tolerance or TL072 receiver behavior. See `database/source-revision-audits/bmc077-ladder-codes-1156.json`.

## Calibration trim range and initial numerical refusals

The original 100 kΩ feedback trim and 100 kΩ ground resistor imply a conditional ideal gain range of 1–2. At imposed 5 V buffer levels and unloaded output, the 1/12 V target needs approximately 6.667 kΩ and the prose 0.0834 V target about 6.752 kΩ. Across three forced highs, four loads and both targets, 18/24 target conditions fit the original trim range; all six 1 kΩ terminal-load conditions require more than the source trim allows. The initial high-gain controlled-voltage-source ngspice representation agrees in only 74/120 five-code observations at the original 100 nV numerical limit; 46 refusals remain, with worst 1.214 µV. These are numerical comparison refusals distinct from the six trim feasibility refusals; the limit is not changed. Actual TL072 headroom, calibrated supply, load and physical trim are still unqualified. See `database/source-revision-audits/bmc077-calibration-1157.json`.

## Equivalent numerical representation

The initial 46 numerical refusals are independently investigated by replacing the single high-gain dependent voltage source with a mathematically equivalent transconductance/internal-resistance/buffer representation (same gain 1e9, all original passive components and imposed parameters unchanged). At the unchanged 100 nV comparison limit all 120/120 observations now match; all 46 prior numerical refusals recover and no new failures arise (worst 10.34 nV). This isolates a numerical representation/conditioning effect rather than changing the circuit or tolerance. The original six target trim feasibility refusals remain, and the model is still not a real TL072 or physical DAC. See `database/source-revision-audits/bmc077-calibration-conditioning-1158.json`.

## Device candidates and imposed load tests

Run `python -m scripts.check_bmc077_devices DIRECTORY` with the pinned TI
[CD4050B](https://www.ti.com/lit/ds/symlink/cd4050b.pdf),
[TL072](https://www.ti.com/lit/ds/symlink/tl072.pdf) and
[LM78L](https://www.ti.com/lit/ds/symlink/lm78l.pdf) sheets under their original filenames.
The [candidate record](../../database/source-revision-audits/bmc077-devices-1162.json)
preserves the SCHS046L page 4 polarity discrepancy. Table 7-2 and the
device description agree on noninverting behavior. Only the 5 V pin
test uses the 1.5/3.5 V bounds. The author warns that inputs above 5 V
can raise the output despite the description of fixed output levels.
Leave those inputs unclassified. The drawing shows only 10 nF across
the regulated rail against the candidate's recommended 100 nF minimum.
TL072CP output swing at ±15 V cannot qualify the filtered ±12 V circuit.

Run `python -m scripts.check_bmc077_stress` for the [DC results](../../database/source-revision-audits/bmc077-stress-1171.json).
The 125 Ω and 615.38 Ω stresses use slopes from the rail to a single
25 °C sink or source test point. Actual output impedance remains unknown.
Forced 0.4/4.6 V branch demand peaks at 12.80 µA sinking and 14.66 µA
sourcing. Neither those voltages nor a constant diode drop are guaranteed.
All 1,536 terminal comparisons meet 100 nV, including the six infeasible
targets evaluated at the stop. The largest error is 10.34 nV.

| Independent resistor endpoints | Nonmonotone sets of 4,096 | Worst 31 to 32 step | Open output peak error after IN6 trim with both impedance stresses |
| --- | ---: | ---: | ---: |
| ±0.1% | 0 | 73.05 mV | 5.03 mV |
| ±1% | 0 | 27.36 mV | 36.36 mV |
| ±5% | 1,914 | −175.72 mV | 166.65 mV |

These are imposed endpoints. The BOM does not specify a distribution.
The [transition check](../../scripts/check_bmc077_transition.py) enumerates
720 single-toggle orders per direction at the major carry, spanning
all 64 subwords. Actual skew, glitch amplitude and duration remain open.

## Compiled diagnostics

Run `python -m scripts.check_bmc077_compiled` and `python -m scripts.check_bmc077_split`.
Settled six-bit words have no sample clock. At 100 nV, both hosts reproduce
5/64 V steps. For 1/12 V and 0.0834 V, JavaScript passes all codes but
[native single outputs](../../database/source-revision-audits/bmc077-compiled-1174.json)
miss 18 and 34 codes respectively. Nearest binary32 alone misses 10 and 13.
The separate [two-word experiment](../../database/source-revision-audits/bmc077-split-1176.json)
passes 133 words per target and host only with binary64 reconstruction.
No single-output waiver, ABI, plugin, calibrated hardware or physical equivalence follows.

## Independent resistance bounds for the unloaded ladder

Run `python -m scripts.check_bmc077_step_bounds` to regenerate both
witnesses and their 128 DC comparisons. This calculation keeps the six
sources at exactly 0 or 5 V, the receiver open, and the **same** twelve
resistances for both codes of each step. All twelve vary independently
about their 100 kΩ or 200 kΩ nominal values by up to a common fraction.

A single increment raises one bit and clears all lower bits. That leaves
only six distinct step expressions for the 63 adjacent transitions. Each
step is the output of the same linear network driven by the change of
source voltages. For any one conductance, its contribution to the
augmented nodal matrix has rank one. The determinant of the nodal matrix
and the determinant with the output column replaced by the excitation
are each affine in that conductance. Terms using it in two columns
vanish because those columns would be proportional. The denominator
stays positive for these positive resistances connected to fixed sources.
The ratio is therefore constant or monotone in each conductance with
the others held fixed. Moving each resistance to an endpoint can attain
the minimum. This is why testing all 4,096 corners bounds the interior
for these six steps.

The independent integer reduction matches the earlier matrix extrema
at 0.1%, 1% and 5%. Increasing the allowed deviation enlarges the set
of resistances. Bisection on that nested set gives adjacent limits
to one part per million.

| Allowed deviation | Corners with a nonpositive step | Smallest step (31 → 32) |
| --- | ---: | ---: |
| ±1.5389% | 0 | +3.625599 µV |
| ±1.5390% | 1 | −1.451059 µV |

Each minimizing resistor set was replayed for all 64 codes in ngspice.
The peak voltage difference was below 2 fV on the local run, within the
original 10 nV ladder limit. The ±1.5390% case supplies one
counterexample. Corner counts carry no probability interpretation.
The bound excludes code-dependent buffer impedance, real diode drops,
loading, switching transients and fitted parts. Keep whole-circuit export
blocked pending measurements of the assembled circuit.
