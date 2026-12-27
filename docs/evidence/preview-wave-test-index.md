# Preview evidence index

For the later exact CI run and reproducing the subsequent local checks,
see [Night validation: results and reproduction](night-validation-2026-12-24.md).
The [pinned OpenCV raster review](raster-review-opencv-2026-12-25.md)
records the later image/review-only results on the 25 December checkout.
The [passive WDF comparison](wdf-passive-reference-2026-12-25.md) records
the later exact ChowDSP and ngspice numerical run.

This index describes an earlier Circuit2DSP preview wave. The public baseline
when this handoff was prepared was `28009073faa299764e88d120adfb9c54a6f7fa8a`.
The local validation IDs below identify the original runs; synchronization
may assign different commit IDs. The serial run used source tree
`8554d28cfa4b53d5705f61a8b1784d592184cdc4` and the later focused run used
`eb3b3d205986e6ad00a4c2821911fbaa80386f3a`. This index does not publish all
raw logs or give later trees credit for tests they have not run.

| Scope | Recorded evidence | Limit |
| --- | --- | --- |
| Broad nonbrowser regression | `51f34d8baca0fb01aaeee2d4ba9761825b02e76e`: 559 serial tests, 2 explicit skips, 351.225 s; 26/26 automatic export checks and separate factory software qualification. See [factory coverage and receipts](../factory-package-provenance.md). | Not a full browser, DAW or hardware qualification. |
| Faster first feedback | Four isolated shards on the same `51f34d8` tree ran the same 559 IDs once, with the same two skip IDs, in 150.626 s in one observed pilot. | Different concurrent load; not a general benchmark or evidence of equivalent test ordering. Serial release gate unchanged. |
| Later focused gate | `ff0ba7995e44bebf1b353efa8de97f8e71ffd0d5`: [27 KiCad and 16 numerical diagnostics](../../scripts/check_focus.py), spelling out their narrow scope; Markdown links checked; [3 negative runner regressions](../../tests/test_check_focus.py). The local archives were matched by independent Git-byte replay. | The focused tests and package replay do not constitute a new full serial run. |
| Native KiCad ambiguity | [Importer checks](../../tests/test_kicad_import.py) and [both HTTP mounts](../../tests/test_http_kicad.py): ambiguous scalar fields stay topology-only rather than producing an export. | Does not qualify new component families or turn PDF/photo recognition into proof of wiring. |
| Numerical drive | [Periodic stimulus holdout](drive-adaa-2x-stimulus-holdout-2800907.json), [nonperiodic edge results](drive-adaa-2x-nonperiodic-edges-eb928465.json), and [nonfinite output rejection tests](../../tests/test_drive_adaa_2x_stream_finite.py). | Authored offline numerical tests, not a realtime, physical or product-audio qualification. |
| Timing and target precision | [Alternating-clock transport lab](../alternating-clock-transport.md) and [binary32 zero-input falsifier](../biquad-target-precision.md). | Token transport and rounded state examples are not a hardware BBD or a certificate for every emitted kernel. |
| DAW persistence | [Ardour 8.12 pilot](ardour-8.12-leveler-session-pilot.md): eight silent stages, including save/reopen, envelope storage and Play/Off control checks. [Renoise VST3 procedure](../factory-daw-acceptance.md) is an unexecuted second-OS candidate. | No audio rendered or assessed, no full Gate 9. |

Chromium coverage was incomplete at this earlier checkpoint. DAW signal rendering and
full saved-session acceptance, independent physical measures, and production
readiness are not established by these results. The full gate and the focused
runner deliberately remain separate.

## Compressor reference correction found by CI

The first Factory run exercised all 18 Chromium checks successfully, but
the overall receipt failed at the 44.1 kHz compressor SPICE reference on
ngspice 42. At 0.74 s, one solver trace had no native point exactly at
the end of the declared input step. Interpolating across that step created
a spurious 120.883 mV refinement difference. The test now validates the
held input and samples native output only on the correct side, within
one solver step and before the next ramp. The deck, compressor and
acceptance thresholds are unchanged.

[Four sampling regressions](../../tests/test_factory_compressor_sampling.py)
and the unchanged compressor command passed locally at 44.1, 48 and 96 kHz
on both ngspice 42 and 44.2. On ngspice 42 the largest output refinement
difference was 25.748 µV (75 µV limit). This is a correction to the
qualification reference, not a claim of physical or rendered-audio
validation. A fresh Factory/Chromium run is required for this candidate.

## Expanded numerical preview selection

Run `python -m scripts.check_numeric_preview` on the exact clean checkout
with the project dependencies, KiCad CLI, locked Vult compiler and
libngspice. The expanded selection includes native finite-op-amp and
loaded-follower comparisons, explicit passive contacts, the resistor-T
feedback handoff, attenuator selection and provenance, scope CSV
controls, and release-receipt validation. The runner records each selected
test and declared omission; a skip, dirty tree, or source change does
not count as success. Standard output is reserved for the JSON receipt;
test diagnostics go to standard error.

The bundled KiCad pin-audit method is grouped with media diagnostics
for some of its fixtures. A guarded selection probe rejected those WAV
calls before the writer could open a file. That exact mixed test method
is excluded from this lane, in addition to the existing drive WAV
omission. The six remaining KiCad pin-audit methods stay selected.
This is not a replacement for the full Factory, browser, DAW or release
gate.

## Local hierarchy viewer: close and reopen

The local KiCad hierarchy dialog starts each open with a clear file
selection and invalidates any earlier read. A queued close notification
must not clear a new session. Before this fix, resolving a pending read
after a same-task close/reopen repopulated the report and left the old
file selected.

The [browser check](../../scripts/check_kicad_hierarchy_browser.py)
reproduces that order with a deferred file read, then verifies that a
fresh valid file can still be opened. It also keeps the four existing
invalid-report controls and checks keyboard focus on Escape. On the two
HTTP mounts and the standalone document, the current circuit and its
netlist text stay unchanged and the report never triggers a network
request. This is a read-only Studio workflow, not a schematic
conversion or a full browser qualification.

## Cancel legacy schematic preflight

Studio reads up to 96 bytes of a `.sch` file before detecting an old
KiCad signature. That asynchronous read now belongs to the same
cancellable operation as the rest of the import. Cancel leaves the
current circuit and editor unchanged and returns keyboard focus to
Convert. A late header cannot update the UI or submit the file.

Run `python -m scripts.check_legacy_intake_cancel` against Chromium.
The test defers the header read, cancels via Enter, and releases the
deferred read. It then checks the normal legacy-specific KiCad XML
guidance and confirms that a valid netlist opens next. This test uses
an authored signature, not a KiCad schematic conversion or a media test.

## Selected numerical Factory browser checks

Run `python -m scripts.check_numeric_factory_browser --out /path/to/new-folder`
from a clean checkout with KiCad CLI, ngspice, the locked Vult compiler,
Chromium and Playwright. Set `CHROMIUM_PATH` for a non-default Chromium.
The launcher runs the existing KiCad units, explicit port binding, and
KiCad SPICE checks serially on both HTTP mounts. These compare downloaded
Vult kernels to independent ngspice results, exercise the milli/mega
mutant, and verify refusal and upload recovery behavior. The receipt
binds the logs to a clean source before and after the run.

The launcher fails on attempted media operations and does not run other
Factory stages. It does not replace the Factory release checks or qualify
a candidate for release or synchronization by itself.

## Selected Factory software checks

The clean `d11a049f1cd92368c9f91d5ee4211d941423f12c` source passed 12
existing Factory stages run separately from the full launcher. The
[Factory check list](../../scripts/check_factory_release.py) supplies
the unchanged commands. Eight unittest discovery groups ran 31 tests,
with no skips: attenuator topology, model and CLI; native leveler;
compressor and leveler plugin source; raster; and signed feedback.
The keyboard-startup check ran four mock-control tests; it did not
start a real audio engine. The three C99 checks used in-memory
electrical probes against ngspice without file rendering or audition.

| Factory check | Observed comparison | Discriminating control |
| --- | --- | --- |
| Compressor | At 44.1/48/96 kHz, maximum output error 4.68 µV | Changing the release constant from 80 to 160 ms was detected |
| Diode drive | 801 DC points, maximum error 0.183 µV; at least 5.06 dB alias reduction across six numerical probes | Reversed diode comparison differed by 1.44 V |
| Two-reservoir leveler | At 44.1/48/96 kHz, maximum output error 0.879 µV and maximum gain error 2.92e-8 | Matched-start envelopes diverged by at least 1.74 dB at the three observed recovery times; the single-pole control missed the longer history |

This run complements the three KiCad Chromium checks on the same tree.
The full topology, mixed upload and Factory matrix stages were not run;
those paths can generate or verify media even in a software-only run.
Browser transport and local WAV checks were not run. Neither the
separate software results nor the Chromium subset are an official
Factory receipt, an external instrument conversion, or release
qualification.

## KiCad hierarchy with unpopulated child declarations

The [Anthracite v1.0.0](https://github.com/trope-oshw/anthracite/releases/tag/v1.0.0)
control-board exports show why sheet count alone is not completeness
evidence. At source `f39fc1dfbc49cf633f5ad0a65605b832a0ce1224`,
KiCad 10.0.8 exported the root successfully even when the corresponding
`level-shift.kicad_sch` was absent. Both XML files declared ten sheets.
Without the child schematic there were 134 components, 109 nets and
413 contacts; with it there were 224 components, 154 nets and 629
contacts. The empty export exposed zero cross-sheet nets versus 22 in
the complete export.

The inspection message now distinguishes a declared child sheet with
no components in the supplied XML from a populated one. It recommends
re-exporting the full project if that absence is unexpected. Blank
sheets can be intentional, so a warning does not imply a missing file.
Both responses remain topology-only; no wiring, device-bias model or
DSP is inferred and the active Studio circuit stays unchanged.
