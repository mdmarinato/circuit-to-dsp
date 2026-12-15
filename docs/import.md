# Import a schematic or netlist

[Circuit2DSP](../README.md) · [Documentation](README.md)

To use your own drawing, choose **Convert circuit**. A successful conversion opens **Vult source**. If a scan needs corrections, use [manual review](#reviewed-rc-netlist). The BMC011 reference also offers SPICE and a generated WAV.

| Supported input | Try it |
| --- | --- |
| Vector schematics | [RC](../examples/vector_rc.pdf) · [Series RLC](../fixtures/kicad/series_rlc.pdf) · [Sallen-Key](../fixtures/kicad/sallen_key.pdf) |
| Netlist text (`.txt`, `.netlist`, `.cir`, `.net`, `.sp`, `.spice`), Markdown and PDFs with selectable netlist text | [Text netlist](../examples/loaded_rc.cir) · [PDF netlist](../examples/loaded_rc_multipage.pdf) |
| Reviewed RC scans in PDF, PNG, JPG/JPEG or still GIF | [Low-pass](../fixtures/raster/low_pass_scan.pdf) · [High-pass](../fixtures/raster/high_pass_scan.pdf) |
| Audited BMC011 PDF and compatible color scans | [Wave Animator manual](https://www.bartonmusicalcircuits.com/saw/documentation.pdf) · [Module guide and validation](bmc011.md#bmc011-wave-animator) |

Files can be up to 10 MB. PDFs are limited to 20 pages and standalone images to 20 megapixels. Markdown can contain one fenced `spice` or `netlist` block, or one `.netlist … .end` block. If you have a board photo, supply its matching schematic or a verified netlist. Low-resolution schematics may need a clearer source or manual review. [Tested scan conditions](scans.md#degraded-scan-benchmark) · [Optional local OCR fallback](scans.md#low-resolution-ocr-fallback)

## Reviewed RC netlist

1. Open **Manual review**, mark the symbol region and place the IN, OUT and ground anchors on their wires.
2. Check the proposed connections. If the ink joins anchors from different nets outside the symbol bodies, inspect the crossing and correct the anchors before continuing.
3. Expand a reference or value and choose **Inspect crop** to read the original label. Confirm the values and the full wire paths.
4. Choose **Load circuit and export Vult**. The server checks the reviewed paths against the scan before generating code.

If a pin is open or a value remains uncertain, use a clearer drawing or a verified netlist. [Scan benchmarks](scans.md) · [Supported models](validation.md#verified-coverage)
