# Circuit2DSP conversion and validation plan

The target workflow is to upload a file, convert it, audition the result and download the Vult code. Automatic conversion should preserve circuit connectivity and measured audio behavior under matched conditions. After conversion, users can download the netlist and inspect the evidence. Manual review remains available when connections, values or behavioral details are missing. The interface should identify the gaps and retain what it recognized.

## Inputs

| Input | Conversion path | Evidence required |
| --- | --- | --- |
| Netlist (`.cir`, `.net`, `.sp`, `.spice`, `.netlist`, `.txt`) | Parse text, units, models and subcircuits | Topology, parameters, power supplies, inputs and outputs |
| Markdown (`.md`, `.markdown`) | Locate the netlist block or linked file | An unambiguous block and available dependencies |
| Vector or text PDF | Preserve native lines, symbols and text | Junctions, pins, pages, hierarchy and cross-references |
| Scanned PDF, PNG, JPEG or static GIF | Correct orientation, recognize symbols, wires and labels, then build the netlist | Connections and values consistent with the schematic |
| Schematic or PCB photo | Correct perspective and glare. For a PCB, cross-check both faces against pinouts and the parts list | Trace continuity, vias, orientation and pinout. Internal layers and firmware require additional evidence |

Format coverage and component coverage evolve independently. See the [current converter status](../PROJECT.md) and [image and text intake changes](https://github.com/mdmarinato/circuit-to-vult/pull/31).

## From input to code

1. Detect the actual content, select the relevant pages and record the provenance of each recognized region. Prefer native text and geometry when available.
2. Build a graph of components, pins, nodes, values and units with their source evidence. Distinguish crossings from junctions, check the power rails and flag ambiguous values. Retain the current OCR and add stages when measurements show an improvement.
3. Validate the graph against pinouts and electrical rules. Block automatic export when an open pin, contradictory connection or missing model changes behavior. Point to the source region for each ambiguity.
4. Simulate the circuit and compile the Vult output. For analog circuits, cover response, saturation, dynamics, noise and modulation where relevant. For digital circuits, validate logic levels, input and output vectors, state, reset, clock, timing and firmware as applicable. For mixed circuits, test each block and the interactions between them.
5. Render audio with the same input, amplitude, frequency, controls, supply, initial state, load and sample rate as the reference. Compare each output separately. Match playback levels and document any DC removal or gain adjustment.

## Criteria for a one-to-one match

| Layer | Acceptance criteria per circuit |
| --- | --- |
| Circuit | Match the verified reference's components, values, polarities and pin-to-pin graph, including supplies, controls and outputs. Equivalent node names are acceptable. |
| Code | Compile and run Vult under reproducible stimuli. Test nominal conditions, control extremes and input and output conditioning. |
| Behavior | Compare against independent simulation and, when available, measurements from the hardware. Measure amplitude, offset, frequency, transients and spectrum as appropriate. For digital circuits, match states and transitions within the defined timing window. |
| Audio | Compare recordings with known stimuli and controls. Report alignment, error per output and the tolerance set before testing. For random or noisy sections, compare distributions and spectra. Demos without documented inputs or control positions support timbre comparisons. |
| Automation | Run representative files from upload through audio and code generation without intervention. Report successes, errors and abstentions with the total number of cases. |

Publish the example in the Studio with its source, netlist, code, stimulus and results. Label hand-built reference models and identify circuits supported by the converter.

## Reference catalog and recognition improvements

- Use the Barton master list to select modules suited to the next validation run. Record the official ID, name and category alongside the technical classification, revision, dependencies and rights for each file. Collect materials for active modules. Monotron and other sources remain secondary references. [Barton master list](https://www.bartonmusicalcircuits.com/synthstuff.html#master) · [Source catalog](../database/README.md)
- Audit each module's schematic and pinout, save a reference netlist and prepare test cases. Record which assets are available for inspection, redistribution or training. Collect photos and audio examples with documented conditions when available. Reference audio is optional. Use generated stimuli to test code and document hardware comparisons when matched recordings exist.
- Degrade verifiable originals to 96 and 72 DPI with rotation, noise and compression. Add real photos and circuits with different symbol styles. Split training and evaluation by circuit and variant family. Record symbol, token, pin and wire confusions to guide the next round of labels and rules.
- Measure OCR, symbol recognition and connectivity extraction independently. Train on authorized, annotated examples. Exclude user uploads from the training set by default.
- Preserve the RapidOCR results for the three scans, including **24/24 at 96 DPI, 12 verified drafts and 11 open-pin rejections**. Measure the improvement at 72 DPI on the same reference and evaluate full-module conversion separately. [Benchmark](../PROJECT.md#degraded-scan-benchmark)

## Active modules

**BMC011 Wave Animator** is an analog module with functional conversion from a color scan of the audited signal page. Matched hardware validation is pending. [Module audit](../database/circuits/bmc011/README.md) · [Catalog record](../database/circuits/bmc011/record.json)
