# BMC072 4In-3Out Logic Gates — source boundary

The original author BMC72 page and five-page BMC072 PDF are pinned. The source lists six alternative CD4000 logic populations (AND, OR, XOR, NAND, NOR and XNOR), not six concurrently installed devices. Two two-input gates feed a third master gate. The threshold prose is 0.12 V, but the drawn 100 kΩ/1 kΩ reference is connected to +5 V, giving an ideal 5/101 V = 0.04950495 V before actual loading. The external jack is further conditioned by a diode and 100 kΩ/100 kΩ divider; these statements are not assumed to describe the same physical switching level. The drawing has all four LM339 comparator sections used and the unused logic gate grounded, unlike the prose referring to an unused comparator. The drawn ceramic label 0.01 µF and BOM 0.1 µF remain separate.

Raster graph/convert requests return HTTP 422 and page-3 visual review HTTP 200 needs review. Neither installed alternative gate pinout nor analog/physical operation is certified. See `database/source-revision-audits/bmc072-intake-1141.json`.

## Original author tables

All 96 rows of the six explicitly documented logic populations are extracted from the pinned PDF page-2 tables. Each has 16 unique input combinations and three distinct outputs. Independent two-level Boolean composition matches 96/96 rows and all 288 output bits, including NAND/NOR where the master output is the same gate applied to the two intermediate outputs, not a flattened four-input gate. This certifies the documented Boolean table only; installed chip pinout, analog logic thresholds and finite propagation are not inferred. See `database/source-revision-audits/bmc072-truth-tables-1142.json`.

## Compiled three-output logic diagnostic

A standalone C++ implementation composes the two original intermediate gates and master gate and enumerates possible joint output tuples when any external logic input is unknown. All 486/486 cases (six populations × 81 ternary input combinations) match the independent oracle derived from the 96 original author table rows. All six trace hashes match; 310 cases retain more than one possible joint output tuple rather than coercing unknown inputs or independently inventing impossible master-output combinations. This is Boolean compilation only, not Vult/plugin, analog threshold or physical chip verification. See `database/source-revision-audits/bmc072-compiled-logic-1143.json`.

## Visible original pin and component roles

The source drawing reconciles 21 fixed resistors, two drawn 0.01 µF ceramic and two 10 µF capacitors, four 1N4148 and three LED directions, seven W/T/S jack functions and all 14 numbered roles each of LM339N and 4081N. All four comparators are used; 4081 pins 12 and 13 are grounded, pin 11 visibly has an unwired output stub. The positive input rail alone feeds the 7805L drawing label (BOM 7805 TO-92), and both logic/comparator supplies are +5 V and ground. Header pins 1/2 share a visibly unterminated group, not proven native no-connects; omitted artwork ground connections and fitted alternative chip pinout remain unqualified. See `database/source-revision-audits/bmc072-visible-roles-1144.json`.

## Input diode/divider and conflicting threshold meanings

The original 100 kΩ/100 kΩ input divider and 100 kΩ/1 kΩ +5 V reference are evaluated with explicitly imposed diode drops, input voltages, source resistances and regulated-supply boundaries. All 216/216 independent ngspice DC comparisons pass. The prose 0.12 V versus drawn internal threshold gives 10 different conditional decisions; interpreting the prose as an external jack threshold gives 62 differences against the drawn internal comparison. Twenty conditional sense-node observations exceed their imposed regulated supply voltage. No assumption that the diode alone bounds real LM339 common-mode or input protection is qualified. See `database/source-revision-audits/bmc072-input-boundary-1145.json`.

## LM339 candidate common-mode and offset conditions

The pinned [TI LM339 data sheet SLCS006Z](https://www.ti.com/lit/ds/symlink/lm339.pdf) maps all 14 candidate pin roles to the original LM339N drawing, keeping the data-sheet channel 1/2 naming convention distinct from source input numbers. Of 216 conditional input observations, 36 put at least one input outside each tabulated common-mode interval (VCC−1.5 V at 25 °C, VCC−2 V over full temperature), including 20 sense-node observations above supply. The other input stays in the candidate full-temperature interval in every case. The data sheet explicitly allows one input above supply when the other remains in range, so these are not falsely classified as comparator failure. Eighteen differences lie within each tabulated maximum offset magnitude (5 mV at 25 °C, 9 mV full range). Actual input bias loading, offset, regulator behavior and finite propagation remain unqualified. See `database/source-revision-audits/bmc072-lm339-candidate-1146.json`.

## Conditional open-collector pullup

The source comparator uses a 10 kΩ pullup to the regulated rail for each logic input. Imposed released-collector leakage or forced low collector voltages and separate hypothetical receiver currents are evaluated at three rail boundaries. All 63/63 independent ngspice observations agree with the DC expressions; six conditional released-node cases rise above their imposed rail when the imposed receiver sources current. Twenty-one cases at nominal 5 V can be classified against the separately pinned candidate CD4001B table only; off-table rail cases (42) retain an unknown classification. These are not actual LM339 sink/leakage or CD4000-family input characteristics, nor a proof of all six populations. See `database/source-revision-audits/bmc072-open-collector-1147.json`.

## Conditional gate output demand

Each source Q output drives a 1 kΩ series terminal resistor and a separate 1 kΩ LED branch. Forty forced-output, LED-drop and output-load DC cases match independent ngspice expressions. Four forced-5 V cases have terminal voltages below the diagnostic 4.95 V boundary; eight cases at the separately pinned CD4001B 4.6 V/5 V supply table condition demand more current than its specified minimum sourcing capability (not its maximum). This does not establish actual output swing or the behavior of all six alternative chips. Fanout into the master gate, fitted LED and dynamic output drive remain unqualified. See `database/source-revision-audits/bmc072-gate-output-1148.json`.
