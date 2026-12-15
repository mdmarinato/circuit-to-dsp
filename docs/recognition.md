# Schematic recognition

[Import guide](import.md) · [Scan benchmarks](scans.md) · [Roadmap](roadmap.md)

These changes apply to the current source tree. The 0.4.1 download predates automatic detection.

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

Save one of these original [CircuitJS examples](https://github.com/sharpie7/circuitjs1/tree/dd47cf43a1baa91e2d6ae0f5884ccf0f589989bf/src/com/lushprojects/circuitjs1/public/circuits) as a text file and open it in Studio. The reader maps a single sweep source, output probe and ground. Wires join at explicit endpoints. Passive elements use SI values and zero initial conditions. Scope displays and sweep settings are excluded from the DSP.

| Original | Independent reference |
| --- | --- |
| [Low-pass](https://raw.githubusercontent.com/sharpie7/circuitjs1/dd47cf43a1baa91e2d6ae0f5884ccf0f589989bf/src/com/lushprojects/circuitjs1/public/circuits/filt-lopass.txt) | 187 Ω series, 10 µF shunt |
| [High-pass](https://raw.githubusercontent.com/sharpie7/circuitjs1/dd47cf43a1baa91e2d6ae0f5884ccf0f589989bf/src/com/lushprojects/circuitjs1/public/circuits/filt-hipass.txt) | 10 µF series, 35 Ω shunt |
| [Band-pass](https://raw.githubusercontent.com/sharpie7/circuitjs1/dd47cf43a1baa91e2d6ae0f5884ccf0f589989bf/src/com/lushprojects/circuitjs1/public/circuits/bandpass.txt) | 250 Ω series, 0.5 H and 31.7 µF in parallel to ground |

All three matched the expected component values, pin connections and generated Vult. This measures text import separately from image recognition.

## External drawings

The [external check](../scripts/check_external_drawings.py) reads only sample images from these pinned revisions. It tests the CGS26 lookup and the passive geometry detector. Images are reduced to fit 1800 × 1800 pixels. TIFF is read offline for this comparison.

| Source | Samples | Upstream licensing information |
| --- | ---: | --- |
| [C-R-Kelly / CircuitSchematicImageInterpreter](https://github.com/C-R-Kelly/CircuitSchematicImageInterpreter/tree/343bc821ad9831c26d12597dd62dfa5ce5101620) | 2 TIFF test images | MIT |
| [aaanthonyyy / CircuitNet](https://github.com/aaanthonyyy/CircuitNet/tree/7cbc99b976ccdfa9dccc9ad001a74acaaa5b35cb) | 10 circuit photos | README states MIT. No separate license file found. |
| [JKc66 / CircuitVision](https://github.com/JKc66/CircuitVision/tree/25bfaee5b7c49189ca3ee20654f0e4786e675f6c) | 8 examples | Apache 2.0 |
| [wanghaoyu6661 / Hand-Drawn-Circuit-Diagram-Recognition](https://github.com/wanghaoyu6661/Hand-Drawn-Circuit-Diagram-Recognition/tree/5e5a957f41bdb60f4835fb7c887452a6dc469520) | 5 input images | No top-level license found. |
| [gadhvirushiraj / page2circuit](https://github.com/gadhvirushiraj/page2circuit/tree/a523b7626ed97d51a6ecd47cd3b6a489b134d796) | 1 README input | No top-level license found. |

**Result** — 26 of 26 drawings required review. None produced an automatic graph or a CGS26 match. These examples span different circuit families and lack a shared verified netlist set. The result measures abstention only. None of the five projects contributes executable code, weights or bundled media to Circuit2DSP.

The same check verifies the [CGS26](references.md#cgs26-analog-logic) photo, logic drawing and mixer separately. Six JPEG variants use widths of 300, 400 and 800 pixels at quality 80, alone and on a white canvas. All six yielded a tentative match.

## Reproduce the external check

From the project root with the review environment active, run the following command. It needs Git, curl, network access and a separate directory for the upstream files. Existing clones must already be at the pinned commits. Omit `--clone` to reuse the copies. The report includes individual image hashes and reasons for review.

```sh
python scripts/check_external_drawings.py ../circuit2dsp-references --clone > ../drawing-results.json
```

Respect upstream terms for individual assets. The [CircuitJS source](https://github.com/sharpie7/circuitjs1/tree/dd47cf43a1baa91e2d6ae0f5884ccf0f589989bf) includes GPL v2 terms. The checker validates the downloaded text and CGS26 files by SHA-256 and keeps them outside the repository.

[Licenses and credits](licenses.md) · mdmarinato
