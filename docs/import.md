# Import a schematic or netlist

[Circuit2DSP](../README.md) · [Documentation](README.md)

**Before importing**, choose where to process the file. Online Studio sends circuit files to the server. For private designs, [run the Python service locally](install.md#run-locally). Opening the standalone HTML file reads netlists in the browser and downloads PDF.js from cdnjs for PDF text extraction. Review [what exported reports include](../.github/SECURITY.md) before sharing them.

Choose **Convert circuit** or drop one file onto Studio. Opening a file stops playback. Once the simulation loads, use **Listen to circuit** or **Validate output**. The import status reports Vult availability separately. A successful conversion opens **Vult source**. If a scan needs corrections, use [manual review](#reviewed-rc-netlist). The BMC011 reference also offers SPICE and a generated WAV.

| Supported input | Try it |
| --- | --- |
| Vector schematics | [RC](../examples/vector_rc.pdf) · [Series RLC](../fixtures/kicad/series_rlc.pdf) · [Sallen-Key](../fixtures/kicad/sallen_key.pdf) |
| Netlist text (`.txt`, `.netlist`, `.cir`, `.net`, `.sp`, `.spice`), Markdown and PDFs with selectable netlist text | [Text netlist](../examples/loaded_rc.cir) · [PDF netlist](../examples/loaded_rc_multipage.pdf) |
| Single-sheet KiCad XML netlists (`.xml`), in server-backed Studio | Export XML from KiCad; Studio lists declared components, nets and pin contacts. For noncanonical port labels, [choose the exact signal nets](kicad-audit.md#signal-ports-with-different-labels). Unsupported DSP models leave the existing circuit active. When the XML identifies a missing numbered contact, open internal net, missing or invalid passive value, unsupported simulation override, contradictory pin declarations, or unsupported component model, Studio names it and suggests what to check in the source design. When stock physical LM555 symbols declare a confirmed output-to-trigger connection, Studio explains the physical-model boundary and preserves the initial projection error. It does not add wires or substitute parts. Nonempty simulator parameters, alternate models and unsupported pin mappings are not dropped in favor of the visible value; see the [KiCad override control](evidence/kicad-simulation-override-2026-12-30.md). Explicit two-terminal library and instance pin declarations must agree with the modeled contacts; see the [missing contact control](evidence/kicad-literal-pin-declarations-2026-12-30.md). Explicit net codes must be complete, canonical and distinct; inconsistent code/name evidence is rejected before topology inspection. |
| KiCad-style passive SPICE exports (`.cir`), in server-backed Studio | Open an unedited supported R/C/L export with recognizable IN, OUT, and GND nets. The original net names remain available in the [source audit](kicad-audit.md#passive-spice-exports). |
| Passive SPICE AC test decks (`.cir`), in server-backed Studio | Read a titled deck with a single unit AC test source, literal R/C/L rows, and one final decade, octave, or linear sweep. Studio imports and exports the passive network only. It does not run the excitation or sweep. [Supported envelope and examples](evidence/passive-ac-spice-intake.md). |
| Reviewed RC scans in PDF, PNG, JPG/JPEG or still GIF | [Low-pass](../fixtures/raster/low_pass_scan.pdf) · [High-pass](../fixtures/raster/high_pass_scan.pdf) |
| Audited BMC011 PDF and compatible color scans | [Wave Animator manual](https://www.bartonmusicalcircuits.com/saw/documentation.pdf) · [Module guide and validation](bmc011.md#bmc011-wave-animator) |

DipTrace schematic projects (.dch) are not converted directly. Export or print
the schematic to PDF for inspection, or supply a compatible SPICE netlist.
Choosing or dropping a .dch file does not upload it or replace the active
circuit.

Legacy KiCad `.sch` files are schematic sources, not netlists. Open the source
with a compatible KiCad version and its matching symbol libraries (including
the original `-cache.lib` when provided; see the [KiCad schematic editor
manual](https://docs.kicad.org/10.0/en/eeschema/eeschema.html)). Verify its
components and connections before exporting a non-empty KiCad XML netlist. A
successful export command is not enough: an XML with no components or nets
cannot establish circuit connectivity. If the schematic cannot be opened
reliably, ask the author for a current XML export from the matching revision.
Studio does not substitute symbols or upgrade the schematic automatically.

Files can be up to 10 MB. PDFs are limited to 20 pages and standalone images to 20 megapixels. Markdown can contain one fenced `spice` or `netlist` block, or one `.netlist … .end` block. Close a netlist fence with the same fence character and at least its opening length. In a flat text netlist or flat fenced deck, put all active circuit lines before the terminal `.end`. Only blank lines and full-line `*` comments may follow it. In an explicit text wrapper, circuit records must all be inside the selected block; Markdown and selectable PDF prose may surround the block, but additional circuit-shaped records or directives outside it are rejected rather than silently projected away, including [attached SPICE option, dependency and model-card records](evidence/markdown-spice-record-boundary-2026-12-30.md). The [standalone intake](evidence/standalone-spice-markdown-2026-12-30.md) also refuses unresolved dependencies and extra circuit records before selecting a Markdown block. Upload separate decks separately. Studio can match the [published CGS26 board photo](references.md#cgs26-analog-logic). Other boards need a matching schematic or verified netlist. Low-resolution schematics may need a clearer source or manual review. [Tested scan conditions](scans.md#degraded-scan-benchmark) · [Optional local OCR fallback](scans.md#low-resolution-ocr-fallback)

## Automatic detection in the current source tree

Use [Inspect schematic](recognition.md#inspect-a-schematic) to examine components and wire groups on the same page. You can download the evidence even when a circuit requires more modeling work.

With [local review tools](install.md#optional-features) installed, open a single scan and select **Detect circuit and wires**. Check the suggested ports and every label before confirming. A broken path requires a better drawing. [Supported layouts and examples](recognition.md)

Studio also reads selected [CircuitJS text drawings](recognition.md#circuitjs-text-drawings). To load the Monotron instrument, use the [original Korg PDF](references.md#korg-monotron-delay). A match selects a known model.

## Component labels and connectivity

Use `in`, `out` and `0` (or `gnd`). Try the [RC bridge](../examples/bridge_rc.cir), [loaded RL filter](../examples/loaded_rl.cir) or [parallel resonator](../examples/parallel_resonator.cir). Values can include `4k7`, `4R7`, `2M2`, `2MΩ`, `47nF`, `0.1µF` and `10mH`. In a resistor value field, `47R` means 47 ohms and `R47` means 0.47 ohms. Keep each value in one token. Component IDs, node names, model names and digits must be ASCII; the documented ohm and micro unit glyphs are accepted. Unicode lookalikes are refused rather than folded into another identifier. See the [connectivity control](evidence/flat-spice-identifier-boundary-2026-12-30.md). Bare `M` follows SPICE and means milli. Use `meg` for mega.

To import a [diode network](validation.md#diode-networks), use the order `ID anode cathode model`. Choose `DSI`, `DGE` or `DSCHOTTKY` explicitly. Add a fixed capacitor such as `C1 out 0 10n` to include charge storage in the ramp test. For example, the following two junctions conduct in opposite directions.

```spice
R1 in out 4k7
R2 out 0 47k
D1 out 0 DSI
D2 0 out DSI
```

For netlists containing an unknown diode model, bipolar transistor (`Q`), JFET (`J`) or four-terminal MOSFET (`M`), the hosted Studio offers **Download recognized graph**. Supply the device ID, ordered nodes and a model name, for example `D1 out 0 1N4148`. The graph retains pin roles, model names and source locations. Device behavior and model cards are outside the simulation scope, so these uploads cannot be auditioned or exported as Vult.

Text circuit records use ordinary LF, CRLF or CR line endings. Unsupported invisible control and Unicode line/paragraph separators are rejected rather than converted into additional component records. See [text character boundary](evidence/flat-spice-control-boundaries-2026-12-30.md). Typed plain/compressed CircuitJS inputs share that boundary before dispatch to any supported profile; their decoded source hashes remain exact.

Flat SPICE and Markdown netlists accept bounded positive exponent literals
such as `1e3` ohms and `1E-8` farads, in addition to ordinary engineering
suffixes. Use a literal between decimal orders −18 and +12, with at most
three exponent digits. Do not append a scale factor (for example `1e3k`)
or use an expression. The importer normalizes accepted exponents to decimal
without changing component line numbers.

Flat imports refuse active records after a SPICE `.end`, including forms with attached punctuation or comments that ngspice recognizes as a terminator. See the [terminator control](evidence/flat-spice-end-boundary-2026-12-30.md). The [initial-condition guard](evidence/flat-spice-initial-record-2026-12-30.md) also refuses attached `.ic` forms that set a nonzero initial state; use a SPICE simulator rather than export a zero-state approximation. Flat netlist import also refuses `.if`, `.elseif`, `.else`, and `.endif` (including attached punctuation) with the original line number. Resolve the desired variant in a SPICE simulator and export a flat netlist. Otherwise an inactive branch could change the exported circuit. See the [conditional-load control](evidence/flat-spice-conditional.md). The [hierarchy boundary](evidence/flat-spice-hierarchy-record-2026-12-30.md) similarly refuses attached `.subckt` and `.ends` cards; do not project uninstantiated subcircuit definitions as top-level components.

Flat netlist import does not simulate an explicit `.temp` directive (including attached punctuation or a temperature sweep) or a SPICE `TEMP`/`TNOM` option. It reports the directive's line instead of substituting the built-in static diode model's nominal 27 °C. Use the original deck in a SPICE simulator when temperature matters. See the [numeric diode control](evidence/flat-spice-temperature.md).

Flat imports also reject explicit `RSHUNT`, `GMIN` and `CSHUNT` options: they can alter the circuit's response and cannot be dropped as solver metadata. The CSHUNT check includes attached and longer-name forms that ngspice interprets as an assignment. See the [numeric conductance control](evidence/flat-spice-conductance.md) and [implicit capacitance control](evidence/flat-spice-capacitance-2026-12-30.md). The importer also refuses Rseries, including a bare switch, because it inserts implicit series resistance into inductors. See the [RL reference](evidence/flat-spice-series-resistance-2026-12-30.md). The [standalone option guard](evidence/flat-spice-standalone-options-2026-12-30.md) now retains those refusals before local preview or Markdown extraction.

## Reviewed RC netlist

1. Open **Manual review**, mark the symbol region and place the IN, OUT and ground anchors on their wires.
2. Check the proposed connections. If the ink joins anchors from different nets outside the symbol bodies, inspect the crossing and correct the anchors before continuing.
3. Expand a reference or value and choose **Inspect crop** to read the original label. Confirm the values and the full wire paths.
4. Choose **Load circuit and export Vult**. The server checks the reviewed paths against the scan before generating code.

If a pin is open or a value remains uncertain, use a clearer drawing or a verified netlist. [Scan benchmarks](scans.md) · [Supported models](validation.md#verified-coverage)

### Generated oscillator pilot

Server-backed Studio can recognize the included
[grounded Schmitt RC fixture](../fixtures/factory/schmitt-oscillator.cir) and
supported literal component variants by inspection of a SPICE netlist. Choose
**Convert circuit**, select the `.cir` file, and listen to the two-second preview
or download the corresponding C99 source and conversion record. The preview
and C share a 48 kHz anti-aliased, fixed-pitch audio tap. WAV has an additional
short fade at its boundaries. To play the recognized sound, focus the
on-screen keyboard and hold the labeled keys or click them. The keyboard
transposes the loaded steady-state cycle in the browser, using up to 256
partials and tapering high harmonics for each pitch and sample rate. It is
monophonic, with last-note priority and short attack/release ramps. This
transposition does not change the electrical circuit or the fixed-pitch export. For note and gate control
outside Studio, use [Download playable C99](factory-schmitt-voice.md).
The conversion record identifies the source, WAV, C and browser Fourier data.
See the [Web Audio definition of PeriodicWave](https://www.w3.org/TR/webaudio/#PeriodicWave)
for the cosine/sine convention. This does not execute uploaded decks or compile
user code. A successful preview does not certify arbitrary analog circuits,
hardware measurements, external MIDI or a DAW plugin.

A [supported feed-forward compressor](factory-compressor.md) also produces
paired dry/wet WAVs from a built-in test sequence and exports the matching
C99. This is a mono behavioral model, not optical hardware emulation.

The [native diode drive profile](factory-drive.md) accepts a custom
static diode model in one exact antiparallel topology and adds a paired
audition and C99 export. Other diode topologies use the existing Vult path
where supported.

The [two-reservoir leveler](factory-leveler.md) is a distinct native dynamics
profile with history-dependent recovery. It creates paired audition WAVs
and C99 from its explicit SPICE topology or the [supported native KiCad XML fixture family](factory-leveler.md#local-kicad-schematic-qualification).

[Compare your parts inventory with Studio circuits](stock.md).

External model-file directives with the complete case-insensitive .inc or .lib prefixes are refused, including simulator abbreviations. See [dependency-prefix evidence](evidence/flat-spice-dependency-prefix-2026-12-30.md).
