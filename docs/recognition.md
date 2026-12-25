# Schematic recognition

[Import guide](import.md) · [Scan benchmarks](scans.md) · [Roadmap](roadmap.md)

Studio includes page inspection, handwritten suggestions and reviewed passive AC export. Install the [review dependencies](install.md#optional-features) for local use.

## Inspect a schematic

Open a PDF, PNG, JPEG or still GIF with **Convert circuit**. In the upload status area select **Inspect schematic**. The [local review dependencies](install.md#optional-features) enable raster analysis. Inspection can run even when the converter cannot simulate the input.

1. For a PDF, choose a page. Inspect one page at a time.
2. Search by reference, type or value. Selecting a row magnifies the evidence and highlights the wire groups at its pins. **Fit page** restores the whole drawing.
3. Compare the outline, label and value with the original. Turn **Wire groups** or **Junctions and gaps** off to see the underlying strokes.
4. Choose **Download review JSON** to keep the results. The report includes the original file digest, page number, coordinates, component candidates, provisional pin groups and possible breaks. The image stays out of the download.
5. To simulate a supported filter, use [Detect circuit and wires](#detect-a-filter) in Manual review. For a passive network driven by one voltage source, try [Review AC network](#review-an-ac-network). For other designs, supply a separately checked netlist. Inspection leaves the active simulation unchanged.

### Edit a drawing

Open **Correct symbols and wiring**. Pick a highlighted symbol or use the keyboard selector. Add a missing part, remove a false detection or undo a correction. For each pin type a wire group name, or use **Pick** and click a blue wire. Use the same name to join two ends and a new name to separate them. Assign distinct input, output and ground wires. The source preview and original JSON remain unchanged. **Save corrections** records the document hash, page, edited parts, wire assignments and any verified output.

Check the source before confirming. **Validate and open Play music** sends the corrected netlist to the local or hosted converter. It checks OUT against the independent browser solver at 48 kHz with an 8192-sample impulse or a 201-sample diode sweep. Peak disagreement above 1 µV blocks handoff. Editing the draft invalidates its export. This checks two implementations of the chosen circuit. Only the separate [AC review](#review-an-ac-network) checks the source topology and ngspice results.

For vector pages the reader checks nearby printed pin numbers, transistor letters, signs and bar orientation. An unambiguous perpendicular lead suggests a potentiometer wiper. Ambiguous marks, incomplete packages and unmodeled devices need review. Explicit microamp and ohm labels can be handwritten hints. A bounded second reader for tiny horizontal RC pairs fits PDF glyphs and rejects close alternatives. These layouts are development data.

Try the [KiCad RLC](../fixtures/kicad/series_rlc.pdf) and search for L1. In the [Korg PDF](references.md#korg-monotron-delay), search for R71, C21 and R73. Each pair shares one wire group. The three groups agree with the [isolated branch audit](../circuit2dsp/monotron_audit.py).

### How to read the evidence

| Evidence | Interpretation |
| --- | --- |
| Label only | A reference was found. Its box marks the text or KiCad field area. The body and terminals still need inspection. |
| Shape only | The geometry resembles a supported symbol. The row number is local to this report. |
| Label and shape | A compatible label was paired with a nearby outline or KiCad contacts. Check the pairing, especially on crowded sheets. |
| Wire group | A provisional group of visible strokes. Photos can include sloping segments. Group names are local to a page. Pin order alone does not establish polarity or transistor pin roles. |
| Port or supply | A power, signal or ground label or a recognized ground shape. The report suggests a nearby wire group when unambiguous. Matching names on separate rails remain separate. |

The [inspection endpoint](../circuit2dsp/inspection.py) reads vector geometry and selectable text directly. KiCad field extraction reads literal metadata. For images, the detector uses local contrast, alternating strokes, plates, arcs, circles, triangles and contact geometry. The general label reader runs Tesseract at up to two scales. Conflicting tokens remain in the readings for review. Engineering values include 4k7, 4R7, 0.47 µF and 10 mH when given as single tokens. A bare uppercase M is ambiguous in a drawing.

Supported evidence includes resistors, capacitors, inductors, diodes, transistors, op-amps, potentiometer wipers, open switches, two-throw selectors, rows of connectors and named test points. Pushbutton identification uses reference or type text. Wire tracing treats a four-way crossing without a dot as separate paths. A visible dot or T contact can join paths. Gaps, thick lines, oblique leads, small symbols, overlapping labels and unfamiliar styles can lead to extra or missing groups. The inspector does not reconstruct hidden PCB traces or validate electrical behavior.

### Vector contact checks

A resistor can be rotated in a vector PDF. The reader checks alternation along the symbol's own axis. Orthogonal wire fragments are merged along each axis before the junction test. A four-way crossing requires a dot to join. A T contact still joins. A pin on two distinct groups remains unresolved.

For rectangular ICs, the generic reader needs one enclosed U or IC reference and at least four visible external contacts on two or more sides. Multiple matching outlines block the assignment. Contacts record locations only. Pin numbering, device models and diagonal wire routes need additional evidence.

### Hand-drawn schematics

On paper photographs, look for **pen strokes** in the inspection summary. Select a two-terminal part to see each wire identifier at its pin. A question mark means that the inspector could not assign a unique wire. Turn off **Wire groups** to see the original ink.

The [photo reader](../circuit2dsp/inspection_sketch.py) estimates paper brightness in each colour channel. It looks for alternating bends, enclosed loops, opposed capacitor plates and sources with two leads. The [wire tracer](../circuit2dsp/sketch_wires.py) follows thinned strokes at their original angles. At a four-way intersection it checks the ink thickness and arm directions before joining paths. For tilted captions, the OCR pass estimates a common angle from long wires and maps the text boxes back to the original drawing. A missing or ambiguous contact can still leave a terminal unresolved.

For tilted photos with 2–16 detected parts and no reported break, the reader can retry up to nine angles around the dominant wire direction. It compares device classes and the parts meeting at each node. A replacement needs at least two matching views with a source, distinct terminals and no dangling nodes. With no common tilt and an incomplete graph, the reader can search around zero degrees. If the first retries disagree it can check two contrast thresholds and two larger sizes within the 1200-pixel limit. It maps the selected geometry back to the uploaded image. Check the overlay even when several views agree.

High-contrast scans can also enter pen-stroke review. The reader requires a source outline with two leads and a visible sign pair or arrow, plus a passive component. It preserves open strokes. Unmarked four-way crossings need one unambiguous pairing of opposite arms. A red ring marks an ambiguous crossing and the affected pin assignments stay empty.

Before a detached Ω, the reader can split two or three connected digits when every bridge is thin and each resulting stroke is tall and connected. A leading decimal point or comma needs separate baseline ink and an explicit unit, as in `.47µF` or `,5mH`. These remain review hints.

The [handwriting reader](../circuit2dsp/sketch_readings.py) checks resistance, voltage, current, capacitance and inductance labels. Examples include `2R2`, `4k7`, `10mV`, `4,7uF` and `5mH`. It checks the number of glyphs, decimal ink and proximity to a single compatible part. A wide arch with two feet can indicate Ω. Tilted labels get a second pass aligned to the wires. Two scales must agree except for a missing leading 1 supported by a separate tall, narrow stroke. Competing values for the same part stay unresolved.

The reader accepts explicit `2MΩ`, `1M2`, `4n7F` and `3m3H`. Bare `M` is ambiguous. A narrow bridge between two tall strokes before a separately identified Ω can trigger another two-scale reading. Ambiguous splits or conflicting suggestions leave the value open for review.

A handwritten V can touch the last digit of a voltage. When the strokes meet only near the baseline, the reader checks for two arms converging at a central foot. It can then space the digit crops apart for a second reading. The source overlay keeps its original coordinates. A small speck above and to the left of the first character can be excluded from the count. A mark near the baseline still needs review. The reader withholds a V suffix on an arrow source or an A suffix on a source with polarity signs. A trailing **?** in the list marks a suggested value. Source details can suggest a positive terminal or the tail of an arrow. These hints appear in the review JSON. The electrical fields stay blank until you enter them.

[Regression tests](../tests/test_sketch.py) cover an unevenly lit divider at −17°, 0° and +14°, an open lead at +12° and oblique crossings with and without a dot. Strong glare, perspective distortion, an incomplete crop or handwriting touching a wire can change the result. The input file stays unchanged.

### Review a DC network

For a page containing only resistors and independent DC voltage or current sources, the [local review tool](../scripts/review_dc.py) can write a SPICE operating-point deck. Install the [review dependencies](install.md#optional-features) and run these commands from the project root. Replace the drawing path with your own file.

1. Inspect the page in Studio. Check that all parts are present exactly once, that wires are continuous and that every junction and terminal matches the drawing. If the groups are incorrect, stop and correct the input.
2. Run `python scripts/review_dc.py drawing.jpg > review.json`. Use `--page 2` for the second page of a PDF.
3. Edit the blank fields in `review.json`. Set `ground` to a wire such as `W4`. For each part, set a unique `name` such as `R1`, `V1` or `I1` and a positive numeric `value` in ohms, volts or amperes. Set `first` on each source to the wire at its positive terminal or the tail of its current arrow. Preserve the recorded pins and file digest.
4. Run `python scripts/review_dc.py drawing.jpg review.json > reviewed.cir`. The tool reads the original again, checks the review and prints the deck. Review the connections before running it with ngspice.

The tool rejects stale pin data, missing parts in the review, suspected breaks, unassigned terminals, dangling nodes, shorts across a device, floating DC groups and loops of ideal voltage sources. It cannot detect every omitted part or verify the operator's values. Studio keeps the simulation unchanged. This workflow produces no Vult export.

### Review an AC network

The [local AC tool](../scripts/review_ac.py) supports one grounded voltage source and up to 32 passive R, L or C branches with at most 12 unknown nodes. Follow the [build guide](build.md) for the review environment, ngspice, Node and the locked Vult compiler. Check every connection against the image in Studio before proceeding.

#### In Studio

1. Choose **Inspect schematic → Review AC network**. The section appears for a candidate voltage source and two to 32 passive devices. Stop if a part is missing or the drawing contains a current source. Open pins and suspected wire breaks block the form.
2. Use each **Inspect** button to locate the part on the drawing. Check both wires and enter the value in the indicated unit. For capacitors and inductors you can select signed **Reactance (Ω)** at the reference frequency.
3. Check any suggested IN, ground and OUT wires. The reader needs a visible positive sign, a connected passive network and a unique internal wire or explicit OUT label. It assumes the other source terminal is ground for this review. Ambiguous or conflicting port labels suppress the suggestion. The CLI exposes the same optional `ac_anchor_hints`. Select the source's positive terminal. Verify the ground shown for the other terminal, select an output and fill in frequency and phase. Check the confirmation box and select **Validate AC and compile Vult**.
4. After validation, use **Compare at** to inspect each internal wire's gain and phase relative to the input. The table uses the physical ngspice frequencies. Only the wire marked **Vult** is compiled. To switch outputs, select another wire in the form and confirm again.
5. Download the validated Vult and AC results. The JSON includes the review, netlist, output phasor, frequency grids and errors. Changes to the form invalidate both downloads. Switching pages or files clears the form.

Use a Studio server with the build dependencies installed. Validation resubmits the drawing to the same server and runs the checks in a separate process. The active simulation stays unchanged. The review can still miss omitted parts or incorrect manual values.

#### From the command line

1. Run `python scripts/review_ac.py drawing.jpg > review.json`.
2. Choose observed wire identifiers for `ground` and `output`. Set the source's `first` to its positive terminal. Its other pin must be ground. Choose an output distinct from both. Enter `frequency_hz` (1–20000) and `phase_deg` (−180 to 180).
3. Give each part a unique name such as `V1`, `R1`, `L1` or `C1`. Supply positive numeric values in volts, ohms, henries or farads. For a signed reactance at the stated frequency, leave `value` as `null` and add `reactance_ohm` (positive for L, negative for C). Without a reference frequency the component value is underdetermined.
4. Verify the values, ports, polarity and pins, then set `confirmed` to `true`. Run `python scripts/review_ac.py drawing.jpg review.json --vult model.vult > validation.json`. Choose a new model filename. Omit `--vult` to include the source in the JSON instead.

#### Checks shared by Studio and the CLI

The validator compares complex unit-input responses at every non-source wire from a nodal solve and ngspice at 20, 100, 500, 1000, 5000, 10000 and 20000 Hz plus the chosen frequency. Relative and absolute tolerances are 10⁻⁶ and 10⁻⁸. Only then does it generate and compile Vult. It checks an 8192-sample impulse at 48 kHz against ngspice with tolerances of 10⁻⁵ and 10⁻⁷. The digital frequencies follow the inverse bilinear map `fs / π × atan(π f / fs)`. This checks implementation accuracy at mapped frequencies. Audible frequency warping remains possible.

Failed checks, unsupported models and unsettled impulses block export. The JSON records both frequency grids, maximum absolute complex errors and the output phasor as real and imaginary volts. Each entry in `probes` contains the netlist node, complex voltage at the chosen frequency, unit-input transfer pairs in `analog_hz` order and the maximum nodal error. Source amplitude and phase apply to the voltage phasors. The exported filter takes its input from the host.

### Regression cases

The [inspection tests](../tests/test_inspection.py) cover switch contacts, a separate wiper, three transistor leads, a four-pin connector, op-amp inputs, a diode, a crossing, a junction, an open conductor and multi-page selection. The KiCad examples exercise RLC and Sallen-Key layouts. The Korg test checks a subset of references, values and connectivity. On that exact PDF the inspection report contains 160 paired references, 43 label-only candidates and 12 shape-only candidates. Search for F3 or IC5 to see [named or numbered contacts](references.md#mixer-and-transistor-filter) and their wire groups. These counts include multi-unit parts and test points. They cannot be interpreted as a count of verified physical devices.

## Detect a filter

1. Install the [review tools](install.md#optional-features). Open a PNG, JPEG, still GIF or single-page raster PDF in **Convert circuit**. Start with the [high-pass scan](../fixtures/raster/high_pass_scan.pdf).
2. Open **Manual review** and choose **Detect circuit and wires**. Check the left input, output, lower ground and any intermediate node against the original. This mode expects horizontal series components, vertical shunts and three exposed ports.
3. Review the path at each pin. Correct missing or misread references, decimal points and units. Confirm only when the wiring matches. Studio traces the original again before export.
4. If the detector stops, crop to a single filter. For a simple RC pair, try [manual anchors](import.md#reviewed-rc-netlist). For other layouts, supply a verified netlist.

| Test | Result and scope |
| --- | --- |
| Low-resolution label | A second crop recovers the clipped 0.47 µF value at 96 DPI. This case does not establish reliable unit recognition across fonts. |
| Illumination and rotation | A simulated brightness gradient and 5° tilt preserve the two-stage ladder geometry. A separate inverted raster PDF also yields four components. Camera perspective and glare still need real samples. |
| Region and ports | An RC pair and a two-stage RC ladder can produce a draft without operator coordinates. The ladder test compares the port coordinates, netlist and Vult with a known answer. |
| Continuity | Three breaks in the ladder block detection. A series RLC crossing traces through without connecting. Adding a junction at that crossing shorts the expected nets and blocks export. |
| RLC | The KiCad raster test recovers the three components and their paths. It supplies reviewed labels for the final Vult comparison. General inductor styles remain unsupported. |

Run [the regression cases](../tests/test_passive_scan.py) with `python -m unittest discover -s tests -p test_passive_scan.py`. Automatic detection uses a limited range of symbol sizes. A clear drawing can still require review.

## CircuitJS text drawings

Save one of these original [CircuitJS examples](https://github.com/sharpie7/circuitjs1/tree/dd47cf43a1baa91e2d6ae0f5884ccf0f589989bf/src/com/lushprojects/circuitjs1/public/circuits) as a text file and open it in Studio. The reader maps one sweep source, one output probe and a common return across distinct explicit ground symbols. Duplicate ground markers at identical coordinates are rejected. Wires join at explicit endpoints. Passive elements use SI values and zero initial conditions. Scope displays and sweep settings are excluded from the DSP.

| Original | Independent reference |
| --- | --- |
| [Low-pass](https://raw.githubusercontent.com/sharpie7/circuitjs1/dd47cf43a1baa91e2d6ae0f5884ccf0f589989bf/src/com/lushprojects/circuitjs1/public/circuits/filt-lopass.txt) | 187 Ω series, 10 µF shunt |
| [High-pass](https://raw.githubusercontent.com/sharpie7/circuitjs1/dd47cf43a1baa91e2d6ae0f5884ccf0f589989bf/src/com/lushprojects/circuitjs1/public/circuits/filt-hipass.txt) | 10 µF series, 35 Ω shunt |
| [Band-pass](https://raw.githubusercontent.com/sharpie7/circuitjs1/dd47cf43a1baa91e2d6ae0f5884ccf0f589989bf/src/com/lushprojects/circuitjs1/public/circuits/bandpass.txt) | 250 Ω series, 0.5 H and 31.7 µF in parallel to ground |

All three matched the expected component values, pin connections and generated Vult. This measures text import separately from image recognition.

The original [bipolar relaxation drawing](https://github.com/pfalstad/circuitjs1/blob/602b43ac2c3b17ca7afcd6a2649ead84bec6054f/ts/public/circuits/relaxosc.txt)
is supported for **inspection only** on the hosted Studio or local Python
service. Open the original text file and choose **Download oscillator
inspection** to see the literal output limits, timing and feedback component
values, source line numbers, and stored amplifier and capacitor voltages.
The file is not simulated or reset, the previous circuit remains active,
and the inspection cannot export DSP. The separate
[original-engine comparison](evidence/external-profile-trial.md#original-circuitjs-engine-retaining-state-is-not-the-same-as-reset)
explains why saved startup state is significant.

With the local Python service running, the optional browser check uses the
original file and rejects a reversed timing capacitor:

```sh
node scripts/check_bipolar_circuitjs_browser.cjs http://127.0.0.1:3000/ /path/to/relaxosc.txt
```

The [original CircuitJS 555 feedback drawing](https://github.com/pfalstad/circuitjs1/blob/602b43ac2c3b17ca7afcd6a2649ead84bec6054f/ts/public/circuits/555square.txt)
also has a read-only report for the exact catalog source. **Download 555
inspection** identifies the OUT-to-timing resistor and the disconnected
DISCH pin. The report does not infer the topology of edited 555 drawings,
run a simulation or produce an export. The [separate timing bench](evidence/external-profile-trial.md#original-555-with-resistive-output-feedback)
shows why conventional 555 timing is not appropriate here.

```sh
node scripts/check_bipolar_circuitjs_browser.cjs http://127.0.0.1:3000/ /path/to/555square.txt timer
```

## External drawings

The [external check](../scripts/check_external_drawings.py) reads only sample images from these pinned revisions. It tests the CGS26 lookup and the passive geometry detector. Images are reduced to fit 1800 × 1800 pixels. TIFF is read offline for this comparison.

| Source | Samples | Upstream licensing information |
| --- | ---: | --- |
| [C-R-Kelly / CircuitSchematicImageInterpreter](https://github.com/C-R-Kelly/CircuitSchematicImageInterpreter/tree/343bc821ad9831c26d12597dd62dfa5ce5101620) | 2 TIFF test images | MIT |
| [aaanthonyyy / CircuitNet](https://github.com/aaanthonyyy/CircuitNet/tree/7cbc99b976ccdfa9dccc9ad001a74acaaa5b35cb) | 10 circuit photos | README states MIT. No separate license file found. |
| [JKc66 / CircuitVision](https://github.com/JKc66/CircuitVision/tree/25bfaee5b7c49189ca3ee20654f0e4786e675f6c) | 8 examples | Apache 2.0 |
| [wanghaoyu6661 / Hand-Drawn-Circuit-Diagram-Recognition](https://github.com/wanghaoyu6661/Hand-Drawn-Circuit-Diagram-Recognition/tree/5e5a957f41bdb60f4835fb7c887452a6dc469520) | 5 input images | No top-level license found. |
| [gadhvirushiraj / page2circuit](https://github.com/gadhvirushiraj/page2circuit/tree/a523b7626ed97d51a6ecd47cd3b6a489b134d796) | 1 README input | No top-level license found. |

**Automatic conversion** required review for all 26 images. No image triggered a CGS26 match. The examples cover different circuit families and lack a shared verified netlist set.

**Symbol inspection** produced candidate regions on all 26 inputs. The offline geometry check fits each input within 1200 × 1200 pixels and disables OCR. Finding a region does not establish that its type, pins or value are correct.

- On the two CircuitSchematicImageInterpreter TIFFs the expected inventories were 12 resistors, then two resistors, four inductors, one capacitor and one cell. The check recovered these counts and attached all 40 terminals to provisional wire groups. The central crossing of the first drawing has no explicit dot. Its intended connectivity needs confirmation.
- On CircuitVision the check compares detections to the 39 points in the eight original annotations, accepting one match per class and point within 5% of image width. Voltage and current sources share one candidate class. The earlier run matched 13 points, missed 26 and returned 12 unmatched detections. The new run matched 19, missed 20 and returned 20 unmatched detections. Counts by class matched in all eight drawings. Counts alone cannot establish placement. Some annotation points are offset from the visible ink. For example, the source in the three-mesh drawing is near 32% of the width and the annotation places it at 50.6%. The original points and tolerance remain unchanged. This set was used during tuning.
- CircuitNet, Hand-Drawn-Circuit-Diagram-Recognition and page2circuit supply additional photographic and hand-drawn cases. The report lists candidate counts per file. No accuracy estimate is available for those inputs.

The five projects contribute evaluation inputs. Their code, weights and media stay outside the application.

The same check verifies the [CGS26](references.md#cgs26-analog-logic) photo, logic drawing and mixer separately. Six JPEG variants use widths of 300, 400 and 800 pixels at quality 80, alone and on a white canvas. All six yielded a tentative match.

## Public handwriting collection

Use the [preparation script](../scripts/prepare_handwriting.py) with Python, Pillow and curl. Choose a local directory outside the repository. Omit `--download` to verify existing files offline.

```sh
python scripts/prepare_handwriting.py ../circuit2dsp-handwriting --download
```

| Source | Development | Outside tuning | Rights information |
| --- | ---: | ---: | --- |
| [Circuit1K v1, Mohammad Kawsar](https://www.kaggle.com/datasets/mohammadkawsar/circuit1k/versions/1) | 200 | 800 | Kaggle lists the license as unknown. |
| [fding253 / CircuitReaderCV](https://github.com/fding253/CircuitReaderCV/tree/246d9500588c39ca060a7c56b068664e63e88a74/img) | 2 | 2 | No top-level license found. |
| [Team-Vibhav / Circuit-Solver](https://github.com/Team-Vibhav/Circuit-Solver/tree/bdf2afdeb5c2030e60d7f261901bf463aac5b5a8/Sample%20Images) | 0 | 4 | No top-level license found. |
| [garimaa-goyal / Circuit-Solver-1](https://github.com/garimaa-goyal/Circuit-Solver-1/tree/a15bfe3a2861fe78f0826fe792ef6c1d04779127/Sample%20Images) | 0 | 6 | No top-level license found. |

The script verifies the pinned ZIP and [individual originals](../fixtures/handwriting/sources.json) by SHA-256 before indexing. The local `index.json` records 1,014 distinct JPEG hashes, dimensions, original URLs and split assignments. It reads the ZIP in place. Each of the 5,782 Circuit1K boxes has a raw class ID (0–5), normalized center x and y, width and height. The archive supplies no class map or reference netlists. Review usage rights before reuse. Images and upstream labels remain outside Git.

Circuit1K entries 1–200 and [IMG_4818](https://raw.githubusercontent.com/fding253/CircuitReaderCV/246d9500588c39ca060a7c56b068664e63e88a74/img/IMG_4818.jpg) and [IMG_4819](https://raw.githubusercontent.com/fding253/CircuitReaderCV/246d9500588c39ca060a7c56b068664e63e88a74/img/IMG_4819.jpg) are development material. The two photographs depict one RLC circuit. Its [manual reference](../fixtures/handwriting/parallel-rlc.json) includes component centers in each image and a common nominal netlist. The drawing specifies a 20 mV cell and gives no AC test frequency or measured values. Recognition remains incomplete even on the first Circuit1K drawing, where the reader finds both source marks but misses passive devices.

### Layout groups

Use only the 202 development images for tuning. The index uses only existing annotations to screen for related layouts. It converts box centers to pixel coordinates and sorts their pairwise distances by class pair. Each distance is divided by the largest separation in that drawing. Drawings with the same class counts join a group when every corresponding distance differs by at most 0.08. The threshold is a screening heuristic. Grouping includes transitive links, and the smallest SHA-256 in each group provides a stable identifier for a fixed inventory. The two manually transcribed photographs share their own group.

| Index split | Images | Use |
| --- | ---: | --- |
| `development` | 202 | Available for algorithm development. |
| `quarantine` | 26 | Linked to at least one development image. Exclude from evaluation. |
| `unclassified` | 17 | Twelve images without box annotations and five with too few centers. Hold for manual review. |
| `reserved` | 769 | Candidates in 660 provisional groups. Keep each group together for later evaluation. |

Rotation, mirroring, translation and uniform scaling preserve the distance signature. Different wiring can share one signature, and annotation errors can split related drawings. Verify topology, authorship and labels before claiming independent performance. No recognition scores use these 812 images.

## Reproduce the external check

From the project root with the review environment active, run the following command. It needs Git, curl, network access and a separate directory for the upstream files. Existing clones must already be at the pinned commits. Omit `--clone` to reuse the copies. The report includes individual image hashes and reasons for review.

```sh
python scripts/check_external_drawings.py ../circuit2dsp-references --clone > ../drawing-results.json
```

### DC comparison with ngspice

After the external check, run the [DC comparison](../scripts/check_sketch_networks.py) with the same clone directory and `libngspice.so.0` installed.

```sh
python scripts/check_sketch_networks.py ../circuit2dsp-references > ../dc-results.json
```

The test inspects each original JPEG, identifies parts using manually reviewed locations and compares the set of connected devices at every node against a hand transcription. Each SPICE deck uses the detected wires. The review supplies ground, source type and direction, and SI values. The reference voltages follow Kirchhoff's current law. The absolute error limit is 1 µV at each probe.

| CircuitVision drawing | ngspice operating point in volts |
| --- | --- |
| Series and parallel resistors | 6.000000 |
| Superposition | 6.545455 |
| Reversed source | −1.200000 |
| Horizontal source | 1.333333 and 7.333333 |
| Hand-drawn DC | −0.769231 |
| Wheatstone bridge | 7.258065 and 7.096774 |

All six networks matched the expected connectivity. All eight probes passed. Add `--rotations` to repeat the check at −7°, +7°, −15° and +15°. The script rotates each photograph in memory and adjusts the reference locations. The detector sees only the image. With reviewed values and polarities, **24 of 24** rotations passed connectivity and voltage checks, up from 17.

Use `--extra-rotations` to measure −5°, +5°, −11°, +11°, −19° and +19° separately. All 36 additional views passed with reviewed inputs. At +5° the initial reader confused a handwritten 200 Ω with 100 Ω on the bridge. The reader now withholds the wide first digit.

The script scores suggestions separately against the transcription. An absent suggestion counts as unresolved.

| DC input | Field | Correct | Incorrect | Unresolved |
| --- | --- | ---: | ---: | ---: |
| Six originals | Value and unit | 19 | 0 | 9 |
| Six originals | Source direction | 9 | 0 | 1 |
| 24 rotations | Value and unit | 60 | 0 | 52 |
| 24 rotations | Source direction | 32 | 0 | 8 |
| 36 additional rotations | Value and unit | 86 | 0 | 82 |
| 36 additional rotations | Source direction | 43 | 0 | 17 |

### Perspective comparison

Add `--perspective` to project each of the six originals onto eight trapezoids. For each edge in turn, the script moves its two corners inward by 5% or 10% of the edge length. Only the benchmark transforms the reference locations. The detector receives a PNG and no camera parameters.

| Inset per corner | Reviewed connectivity and voltages | Correct values | Correct directions |
| --- | ---: | ---: | ---: |
| 5% | 24/24 | 69/112 | 37/40 |
| 10% | 24/24 | 61/112 | 37/40 |

The baseline passed 38 of 48 views. A nearby label sometimes looked like a third source terminal, small letters resembled capacitor plates and faint strokes broke resistor contacts. The reader now checks for a polarity mark inside the source, requires external lead evidence for tiny plates and retries ambiguous geometry. All 48 views passed after these changes. The remaining handwritten fields were unresolved. An independent synthetic divider with a projected open wire must still be blocked.

All rotated and projected views reuse the same six development images. They cannot establish accuracy on new handwriting or real camera distortion.

### AC comparison with ngspice

Run `python scripts/check_sketch_networks.py ../circuit2dsp-references --rotations --extra-rotations --ac` with the same clones. The [three-mesh photo](https://github.com/JKc66/CircuitVision/blob/25bfaee5b7c49189ca3ee20654f0e4786e675f6c/examples/ac-three-mesh.jpg) gives reactances. The benchmark **assumes 1 kHz** to derive the component values. With the reviewed 50 V source at −45°, the junction of L1, L2 and C2 measured −7.4201 − j39.2520 V in simulation. The benchmark exports each junction separately and checks that changing the output preserves the node voltage. Maximum absolute complex transfer errors against ngspice were below 5 × 10⁻¹⁰ for the nodal solve and compiled Vult across all 21 comparisons.

| Junction | Voltage at 1 kHz | Maximum compiled transfer error |
| --- | --- | ---: |
| R1, C1, L1 | −6.1468 − j24.1483 V | 4.91 × 10⁻¹⁰ or less |
| R2, C1, L2 | 1.8001 − j3.0295 V | 3.65 × 10⁻¹⁰ or less |
| L1, L2, C2 | −7.4201 − j39.2520 V | 4.84 × 10⁻¹⁰ or less |

The [series photo](https://github.com/JKc66/CircuitVision/blob/25bfaee5b7c49189ca3ee20654f0e4786e675f6c/examples/ac-rlc-phasor.jpg) has a visible gap before the coil. Its terminal must remain unresolved. A separate [series RLC test](../tests/test_review_ac.py) checks a connected network, conflicting values and deliberately incorrect responses. These tests cover reviewed models and simulation only.

Respect upstream terms for individual assets. The [CircuitJS source](https://github.com/sharpie7/circuitjs1/tree/dd47cf43a1baa91e2d6ae0f5884ccf0f589989bf) includes GPL v2 terms. The checker validates the downloaded text and CGS26 files by SHA-256 and keeps them outside the repository.

[Licenses and credits](licenses.md) · mdmarinato
