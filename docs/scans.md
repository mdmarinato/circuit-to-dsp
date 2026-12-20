# Degraded scan benchmark

[Circuit2DSP](../README.md) · [Documentation](README.md)

The three fixtures cover low-pass, high-pass and a deliberate open resistor pin. Reports record OCR outcomes, expected and observed pin routes, alignment and Vult equality. The review checks every span again on export. Small-angle alignment rotates the preview for analysis and maps the evidence back to the uploaded page in Studio. At low resolution, additional sharpening and a straight-span check handle narrow leads and one-pixel transverse offsets. Each proposed connection still requires ink along the complete span.


| Benchmark group | Matching pin candidate sets before → after | Correct OCR fields before → after |
| --- | --- | --- |
| 72 DPI, including reduced contrast | 7 → 11 of 24 | 0 → 0 of 24 |
| 96 DPI, including reduced contrast | 22 → 24 of 24 | 4 → 4 of 24 |
| ±1° rotation | 9 → 22 of 24 | 17 → 22 of 24 |

The original ten drafts still match the reference Vult. The high-pass scan at both tested angles now adds two matching drafts. The open resistor pin blocks drafts in all eleven conditions. A pin observation measures the candidate net set, including an empty set for the deliberately disconnected pin. Full 72 DPI and 96 DPI drafts remain pending.

## OCR in v0.3.1

The 96 DPI OCR follow-up increases correct fields from **4 to 10 of 24** across both contrast conditions and the three fixtures, with one fewer incorrect reading. It preserves all 12 verified drafts and the 11 open-pin controls. Stronger sharpening is limited to scans with adequate contrast, alongside the existing 72 DPI recovery. Independent OCR thresholds did not recover reliable 72 DPI labels. Full automatic drafts at both resolutions remain open. The online Studio includes this change.

## Low-resolution OCR fallback

The existing proposal runs first. For an incomplete scan near 96 DPI, an extra pass sharpens only the label image and retries existing crops at two scales. A recovered label requires agreement at both scales. The Studio exposes the extra readings for inspection. These suggestions still require review. Pin routes use the original wire evidence and continue to gate export.

Zerox renders documents to images and sends them to a vision model for Markdown. Vision Parse provides PDF-to-Markdown extraction with vision models. The Pipe adds document chunks and structured extraction. The relevant design idea is a second visual reading of a bounded region. This implementation keeps the existing pixel coordinates for inspection and reads the crops locally. The three projects were reviewed as references. [Zerox](https://github.com/getomni-ai/zerox/tree/91bbb20c50de86067670aa13833afa1b8a73c22e) · [Vision Parse](https://github.com/iamarunbrahma/vision-parse/tree/d286105f3ff18f034686a122de99ab38191f32a1) · [The Pipe](https://github.com/emcf/thepipe/tree/2b66762faa052c860fb38c59566aea46c47757e9)

For a second local engine at 72 and 96 DPI, create a separate virtual environment for the optional RapidOCR dependencies and opt in when starting Studio:

```sh
python -m venv .venv-vision
. .venv-vision/bin/activate
python -m pip install -r requirements-vision.txt
CIRCUIT_RAPIDOCR=1 python app.py
```

Replace `python app.py` with `python scripts/check_degraded_scans.py /tmp/circuit-vision-scans.json` to run the same benchmark with RapidOCR. The pinned package brings its own recognition model. Studio asks it to read existing label crops on the CPU. The fallback requires two agreeing readings and a syntactically valid RC field. The document stays on the machine running Studio. [RapidOCR, Apache-2.0](https://github.com/RapidAI/RapidOCR) · [Pinned package](https://pypi.org/project/rapidocr-onnxruntime/1.4.4/)

On the same 33-case benchmark, the Tesseract-only retry raises 96 DPI field matches from 10 to 11. With the optional RapidOCR pass, the results are:

| Effective resolution | Correct before → after | Incorrect before → after |
| --- | --- | --- |
| 96 DPI | 10 → 17 of 24 | 4 → 4 of 24 |
| 72 DPI | 0 → 1 of 24 | 0 → 0 of 24 |

All 12 verified drafts and 11 open-pin controls are preserved. These counts measure controlled degradations of three fixtures. Neither resolution produced a complete automatic draft in this run. A physical scan with known values is the next independent check.


## Native-resolution label cross-check

With RapidOCR enabled, incomplete low-DPI proposals get a second reading from a render at the source image's effective DPI. The render is resampled to the original preview coordinates so the Studio can show the same evidence crops. Each crop is read at two scales and two character widths. Conflicting corroborated results leave the current suggestion in place. Around 96 DPI, a stronger matching pair can correct an earlier suggestion while retaining its original readings. At 72 DPI, the cross-check fills unresolved fields only. Wire tracing and draft generation finish before this pass.

The 33-case benchmark with RapidOCR enabled compares this pass with the previous OCR pipeline:

| Effective DPI | Correct before → after | Incorrect before → after | Unresolved after |
| --- | --- | --- | --- |
| 96 | 17 → 24 of 24 | 4 → 0 | 0 |
| 72 | 1 → 6 of 24 | 0 → 0 | 18 |

The same 12 drafts match the reference Vult, all 11 open-pin cases withhold a draft, and the pin candidate sets match the previous run. The 96 DPI total includes label reads from open-pin scans that still require review. The benchmark uses controlled degradations of three fixtures. Independent physical scans remain to be measured.

## Independent raster OCR reference

The Hidden Data Centre LPG/VCA is a separate field-reading benchmark. Its published image shows the KiCad feedback pair R5 (100 kΩ) and C2 (100 pF). The two components share the op-amp output and inverting-input nodes. The check reads four manually bounded fields at controlled reductions of the published raster. It does not infer wiring or export this active circuit. The repository also contains a 72 DPI raster PDF of a different LTspice drawing. [Published KiCad image](https://github.com/thehiddendatacentre/Single_Supply_Synth_Circuits/blob/bd3cfff1c277d348f0425132961e2a2fec6823a2/LPG_VCA/LPG_VCA.png) · [Native KiCad schematic](https://github.com/thehiddendatacentre/Single_Supply_Synth_Circuits/blob/bd3cfff1c277d348f0425132961e2a2fec6823a2/LPG_VCA/LPG_VCA/LPG_VCA.sch)

Download the pinned PNG from that source and run `python scripts/check_external_rc_fields.py /path/to/LPG_VCA.png`. The script checks its SHA-256 before running. On Tesseract 5.5.0, baseline OCR matches 4/4 fields at 144 DPI, 2/4 at 96 DPI and 1/4 at 72 DPI. A second reading directly from the low-resolution raster raises the combined coverage to 4/4 at 96 DPI by recovering both references and to 2/4 at 72 DPI by recovering `100pF`. The report shows the baseline and source readings for each crop. The upstream file is fetched separately and is not bundled.

## Independent-layout recognition baseline

The 0.7.0 reader tries small printed pairs after the normal OCR and wire checks. It fits reference and value strings at four horizontal subpixel positions and preserves faint edges. A competing digit, missing suffix, inconsistent reading or unclear wire path can keep the result open for review. The authored layouts now count as development examples.

[Version 0.7.0](https://github.com/mdmarinato/circuit2dsp/actions/runs/49711551699) with tesseract 5.3.4 and the small-print reader produced exact Vult on **5/12** intact cases from OCR, including 4/4 at 144 DPI, 1/4 at 96 DPI and 0/4 at 72 DPI. Of 48 fields, 20 were correct, 0 incorrect and 28 unresolved. Providing reviewed labels yielded 12/12. All six controls stayed blocked, with zero false acceptances. The separate additional layouts retained 4/4 exact results and blocked both negative controls.

### Source-grid label fitting

Run `make recognition-report` and inspect `build/independent-scans.json`. With Tesseract 5.5.0 and RapidOCR off, the same 12 intact scans increased from 5 to **8 exact exports**. All 12 exported after label review. No incorrect draft passed on these scans. All six negative controls stayed blocked. Four additional intact layouts passed and both additional controls stayed blocked.

| Resolution | Exact before | Exact after | Correct fields after |
| --- | ---: | ---: | ---: |
| 144 DPI | 4/4 | 4/4 | 16/16 |
| 96 DPI | 1/4 | 4/4 | 16/16 |
| 72 DPI | 0/4 | 0/4 | 0/16 |

The [second reader](../circuit2dsp/sampled_print.py) projects small printed glyphs onto the native scan grid instead of comparing sharpened preview pixels. It tries several baselines, sizes and horizontal offsets. It requires an ID and value together, checks the original gap for dropped digits and records the fit error and margin to the next reading. These scores are relative image errors, not probabilities. Wire removal applies to text segmentation only. Conflicting readings, uncertain paths and incomplete labels still need review.

This pass targets horizontal labels near 96 DPI on anchored raster PDFs. The 72 DPI digits and unit suffixes remain ambiguous. These layouts are development fixtures. Exact results on them do not imply arbitrary schematic recognition or physical equivalence.

### Earlier baseline

Run `make recognition-report` to generate `build/independent-scans.json`. The suite digitizes KiCad and authored RC layouts with alternate values, rotated labels, a detour, a sideways capacitor, an open connection and a crossing conflict. It uses operator-provided anchors at 144, 96 and 72 DPI. In the baseline before the small-print reader, with Tesseract 5.5.0 alone, **2/12 intact cases exported using OCR labels**. Among the 48 label fields of intact cases, 11 were correct, 0 incorrect and 37 unresolved. The two cases use the KiCad fixture at 144 and 96 DPI. With optional RapidOCR, **3/12 exported using OCR labels**. Low-DPI runs include correlated variants of the same layouts. Scans from physical devices remain a separate measurement.

With reference labels supplied to simulate manual entry, **12/12 intact cases exported** with Vult identical to the vector reference. This pass uses the proposed wire paths and rechecks them through the reviewed exporter. The report records the anchor coordinates and both export outcomes for each case. Ground anchors now sit on the wire, just inside the drawn endpoint, across the authored layouts and negative controls. Both export paths blocked **6/6 negative controls** in both OCR configurations. The crossed layout reports an OUT-to-ground conflict even when the four individual pin routes are available.

| Source DPI | Exact export with OCR labels (Tesseract) | Exact export with OCR labels (Tesseract and RapidOCR) | Exact export with reference labels |
| --- | ---: | ---: | ---: |
| 144 | 1/4 | 2/4 | 4/4 |
| 96 | 1/4 | 1/4 | 4/4 |
| 72 | 0/4 | 0/4 | 4/4 |

The report's `by_dpi` section records those denominators and field outcomes at each resolution. All 16 Tesseract fields at 72 DPI were unresolved in this suite. The low-resolution review can build a draft when later OCR passes complete the fields and every pin has one proposed route. The draft still requires confirmation and the same wire checks on export.

### Additional low-resolution layouts

The report's `held_out` section keeps a separate denominator for two new drawings and an open-ground control. It varies resolution, contrast, and tilt. The 96 DPI scans use 80% contrast. The 72 DPI scans use 65% contrast and a 0.7° tilt. The layouts exercise quarter-turn resistor labels, a compact high-pass layout, and decimal values. Each case records incorrect numeric tokens and suffixes separately from unresolved readings.

With Tesseract 5.5.0, all four intact cases export exact Vult after confirmation without retyping labels. Both open-ground controls stay blocked. The two tilted 72 DPI drawings now recover 8/8 fields, including `0.22u`, the rotated `6.8k` and the previously ambiguous `150n`. These drawings informed the implementation. In a separate test with changed values (`8.2k`, `150m`, `33k`, `0.47u`), four fields were correct and four unresolved. Both drawings needed manual entry. The original 12-case benchmark remains separate.

For scanned PDFs below 80 DPI with unique pin routes, the last pass reads two isolated words at multiple scales. A reference and value must come from different boxes and agree with existing fields. A leading-zero reading such as `022u` cannot establish a value. The reviewer looks for independent decimal ink and never inserts a point. When only suffixes disagree and no candidate has two-scale support, the original and source-grid readings must agree on the same word. Three scales at each of two contrast thresholds must then repeat the exact token. Otherwise Studio leaves the pair for review.

### Labels below or to the left of a symbol

When the first label search is incomplete and all pin routes are unique, the reviewer also looks below components with horizontal pins and to the left of components with vertical pins. It accepts a reference and value together when two readings agree and both words fit within the crop. At reduced resolution, the second reading uses a rendering at the source resolution. A lone value in an incomplete proposal also needs corroboration on the source grid. In the independent benchmark this left the earlier `7m` misreading of `220n` unresolved while keeping both exact Tesseract exports.

A separately drawn RC regression places the resistor labels below its body and the capacitor labels to its left. At 72 and 96 DPI, the earlier reviewer did not produce a draft. The new pass proposes `R8 68k` and `C4 47n` at both resolutions and the reviewed Vult equals the reference netlist's output. Opening the ground wire blocks the draft at both resolutions. This test uses one layout at two resolutions, with operator-provided anchors.

### Direct source crops for small labels

For a low-resolution proposal with one route per pin, the final OCR pass can map an unresolved label box back to the source raster and enlarge it in one step. It accepts a complete field when two scale readings agree and preserves the preview coordinates used by the evidence panel. The independent-layout benchmark still exports 2/12 with Tesseract alone and 12/12 with reference labels. Both paths block all six negative controls.

A smaller-label variant of the drawn RC fixture at 96 DPI recovers `R3` through this pass. The earlier reviewer left that reference unresolved. The confirmed draft exports the Vult generated from the reference netlist with `R3 39k` and `C6 56n`. At 72 DPI this variant still has unresolved labels.

### Locating shifted labels by their ink

When a partial decimal value touches the right crop boundary, the reader can expand the crop and recheck the suffix at two scales. If the original crop lacks the entire suffix, recovery also requires an isolated decimal point and at least two new columns of ink. The [regression](../tests/test_raster_review.py) withholds the result for a missing decimal, an empty extension or conflicting multipliers.

When a low-resolution proposal has one route per pin and labels still need review, the reviewer searches wider regions above or to the right of each symbol. It groups dark pixels into horizontal word crops, keeps the crop coordinates as evidence, and reuses the two-scale source reader. A small baseline mark between taller strokes can indicate a decimal point. In that case an OCR reading with a missing decimal point is withheld for review.

In the shifted-label regression, the reviewer now produces an exact reviewed export for `R7 125k` and `C3 47n` at 72 DPI and for `R7 12.5k` and `C3 4.7n` at 96 DPI. Earlier OCR left at least one reference unresolved in each case. At 72 DPI the decimal variant remains incomplete. The reviewer withholds `125k` and `47n` for the labels that contain decimal points. The regression uses one drawn layout with different label values and operator-provided anchors.

### Automatic labels at 96 DPI and reviewed export at 72 DPI

The rotated-label KiCad example now proposes all four labels at 96 DPI. Once every pin has a unique route, the fallback tests the two vertical resistor fields in separate crops. It uses a contrast-normalized resistor reference and a nearest-neighbor view of the source raster for the resistor value and capacitor reference. Each recovered field must agree across two scales. Chromium confirmed that the reviewer only needed to confirm the proposed labels and routes, after which the exported Vult matched the vector reference.

At 72 DPI, the same reference exports after the reviewer enters unreadable labels. A nearest-neighbor view locates the symbols, and the exporter checks each span against the original preview with the low-resolution ink cutoff. The same layout with an opened wire stays blocked at both resolutions. The automatic benchmark counts only proposals with no typed corrections.

### Orthogonal wire detours

The raster reviewer can follow multiple right-angle turns when direct routing leaves a pin unresolved. It can start on a shorter lead when a bend occurs before the nominal pin position. The trace uses separate horizontal and vertical runs, excludes component bodies, and forbids turns at a four-arm crossing. The exporter verifies every span against the scan, including the initial lead. Tests cover an unmarked crossing and an open gap on the detour itself.

For the independent suite's `ground-detour` fixture, the bent wire is on the capacitor's OUT side. The ground anchor is placed inside the painted endpoint. All four pin routes match at 144, 96, and 72 DPI. Before counting detected symbols, the reviewer applies the same body proportions used for pin validation. This rejects the extra capacitor candidate formed by two legs of the detour at 96 DPI. The change brings the Tesseract-only benchmark from 6/12 to 7/12 intact cases with all four routes matched. The reviewed Vult matches the vector reference at all three detour resolutions, and cutting a leg blocks export at each resolution.

At 144 DPI, the optional RapidOCR configuration (`CIRCUIT_RAPIDOCR=1`) corroborates both missing references at two scales. With Tesseract alone, the reviewer can enter those references manually. At 96 DPI, Chromium verified that entering the four missing labels and confirming the routes exports the exact Vult reference at a 320-pixel viewport. The 18-case independent benchmark has 2/12 correct exports with Tesseract and 3/12 with RapidOCR. Both configurations block all six negative controls.

## Faded JPEG review

Standalone images with a grayscale range of 32 to 191 levels receive contrast stretching before recognition. The regression uses a high-pass RC drawing at 28% contrast and JPEG quality 82. It recovers four fields and keeps the disconnected variant blocked. This controlled degradation leaves real camera perspective, glare and shadows unverified.

## Dark background images

For standalone images the reviewer inverts grayscale polarity when at least 90% of the border and 75% of the whole image are below level 96 and the brightest pixel reaches 160. The preview, coordinates and upload digest stay tied to the original. The check runs before contrast stretching. A dark frame alone leaves a light page unchanged.

With the supplied region and three anchors, inverted low-pass and high-pass RC drawings in PNG and JPEG (quality 90) produced four unconfirmed drafts. After confirmation all four exports matched the corresponding KiCad Vult source. Both open-wire controls stayed blocked. This is a synthetic polarity test, separate from the independent layout benchmark. See the [separate tests for an inverted PDF](recognition.md) and the [CGS26 photo](references.md#cgs26-analog-logic).
