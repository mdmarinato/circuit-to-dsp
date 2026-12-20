# Which schematic reader should supply the circuit?

[Recognition](recognition.md) · [KiCad checks](build.md#native-kicad-input-and-reference-checks) · [Reader comparison](../scripts/compare_readers.py)

Keep the native KiCad reader as the reference whenever a design file is available. Use the existing vector reader for the supported drawings. A second reader can flag a missing component or a disputed connection for review. Agreement on parts alone cannot identify which node carries the input signal.

## A local experiment on 17 drawings

The [fixtures](../fixtures/kicad) include **12 valid PDFs from six designs** and **five broken controls**. Several variants change only color or PDF annotations. This measures regression coverage on familiar drawings. It gives no estimate of accuracy on unseen schematics.

| PDF group | Circuit2DSP graph vs native KiCad | SchematicNetlist inventory vs native KiCad |
| --- | --- | --- |
| High-pass, including the short-wire layout | 5/5 matched | 5/5 matched |
| Low-pass | 4/4 matched | 0/4. R1 was missing in all four |
| Rotated fields | 1/1 matched | 0/1. C1 had the correct value and was classified as a resistor |
| Series RLC and Sallen-Key | 2/2 matched | 0/2. Both included a spurious A4 part |
| Open pin in three variants, shorted inductor, swapped amplifier inputs | 5/5 rejected | Unscored. The three open-pin cases each returned a one-pin resistor |

The two columns measure **different things**. Circuit2DSP checks identifiers, exact electrical values, ordered pin roles and a one-to-one correspondence between nets with IN, OUT and ground fixed. SchematicNetlist's inventory score requires the same reference designators, device types, literal values and pin counts. Equivalent spellings can miss that stricter text test. The second reader exposed no named IN, OUT or ground on any of these pages. Its pin graphs remain unverified. Guessing these ports from the reference would invalidate the experiment.

## Reproduce the comparison

Use the [development environment](build.md) with KiCad CLI. The run used KiCad 9.0.2, Python 3.12, pdfplumber 0.11.9 and pypdfium2 5.15.2 on Linux. Review the pinned optional reader before running it. Only the initial clone requires network access.

```sh
git clone https://github.com/sphrd/SchematicNetlist.git build/SchematicNetlist
git -C build/SchematicNetlist checkout --detach 16083934b8eecf345b212d174865a4ceb2b70368
PYTHONPATH=build/SchematicNetlist/src python scripts/compare_readers.py > build/readers.json
python -m unittest discover -s tests -p test_compare_readers.py
```

The script reads only bundled fixtures, uses one worker and records the input hash, reader outcome, pin nets, missing port names and warnings. Its exit code checks native behavior. The optional reader supplies diagnostics only. No drafts, simulator decks or audio are exported.

## What to integrate

Only SchematicNetlist was run against these PDFs. The other four reader assessments come from source review.

| Reader and terms | Evidence and decision |
| --- | --- |
| [SchematicNetlist](https://github.com/sphrd/SchematicNetlist/blob/16083934b8eecf345b212d174865a4ceb2b70368/src/schematic_netlist/netlist_export.py) · MIT | Retain the offline comparison. Preserve per-page evidence and warnings. Its HSPICE export allows stub models, and the reader documents uncertainty in semiconductor pin roles. |
| [Sketch-to-Circuit](https://github.com/JeffDaChef/sketch-to-circuit/blob/a660a9e5059fccc22345a06768f7c0d9045a493f/vision/skeleton_graph.py) · MIT | Test its rule for avoiding false diagonal connections around corners. The [wire extractor](https://github.com/JeffDaChef/sketch-to-circuit/blob/a660a9e5059fccc22345a06768f7c0d9045a493f/vision/wire_extraction.py#L497-L501) can substitute placeholder values. Require a traceable label or explicit correction before conversion. |
| [SINA](https://github.com/medal-ece/SINA/tree/263b5579bf79eff896cce1377841de782f26a69a/Netlist%20Generator/IC/program_test/netlist_generator_algorithm_test) · MIT | Evaluate alternative interpretations of wire crossings against known junctions. Keep optional remote naming outside local recognition. Review third-party models and datasets separately. |
| [CircuitSense](https://github.com/daleysoftware/circuitsense/tree/5b8f8f61a9e2bf1960f4cff59746cdf0ef94662f) · GPLv3 | Study port mapping as a separate step after symbol recognition. The documented Tesseract 2.0.4 requirement rules out direct use with the current OCR stack. |
| [schematic-to-spice](https://github.com/stephenmm/schematic-to-spice/tree/f2f7491756fe0690e4d381e340c2f413be18aab9/pipeline) · no license found | Reference only. Investigate whether template matching followed by skeleton tracing helps on low-contrast symbols. Avoid copying code or templates without permission. |

## Next experiment on independent data

1. Start with the [schematic2netlist pin symmetry specification](https://github.com/AJ3729/schematic2netlist/blob/16e9083a7e9d621a78b5111de28880aec4533cde/spec/pin_symmetry.yaml) (MIT code). For a separate electrical score, allow terminal reversal on an ideal resistor. Reverse a diode and swap amplifier inputs as negative controls. Preserve the strict source pin audit.
2. Measure symbol, port and label recovery independently on [Digitize-HCD](https://doi.org/10.17632/rngcz5wtv8.1) (1,277 scans, CC BY 4.0). Compare a geometric endpoint estimate with a learned port heatmap using [this MIT annotation tool](https://github.com/Digitize-HCD/gaussian-heatmap-generator/tree/c8395e974b7328910449549dd11c263336b39305) as a reference.
3. Reserve [CGHD photographs](https://doi.org/10.5281/zenodo.10056817) (CC BY 4.0 for this archive) for testing rotation, lighting and stroke extraction. Keep repeated photos of one drawing together and separate drafters and circuit families across training and evaluation. Preserve dataset credits and version identifiers.

Run the baseline, then change one reader stage at a time. Count full graphs recovered, abstentions and incorrect graphs accepted. Require improved whole-graph recovery on held-out designs and zero new false accepts on the broken controls before changing automatic routing. Run independent electrical checks only after the graph passes.
