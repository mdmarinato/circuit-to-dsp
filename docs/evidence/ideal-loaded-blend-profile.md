# Generic ideal loaded-blend signal profile

This is an original generic signal-transfer kernel for four
independent normalized voltage inputs and two electrical blend
fractions, with two independent outputs. Fixed assumptions:
ideal amplifiers, nominal 100 kΩ input/summing and potentiometer
resistances, 220 kΩ second-feedback resistance, zero input source
resistance and 100 kΩ hypothetical output load. It does not
model rail saturation, device grade, power supply, physical pot
travel or full hardware. Inputs are finite in [-1,1] and
electrical controls finite in [0,1]; no arbitrary physical
control or device interpretation is inferred.

## Checkpoint 659

[Source](../../circuit2dsp/loaded_blend_profile.py),
[diagnostic](../../scripts/check_loaded_blend_profile_runtime.py)
and [receipt](../../database/source-revision-audits/ideal-loaded-blend-profile-659.json)
compile the generic original kernel to actual Vult JS and
C++ and compare both with independent ideal KCL from the
previously measured loaded-blend boundary. 1125 frames and
2250 scalars per host pass the 2 µV normalized voltage
bound; maximum error 1.06e-12 JS and 1.70e-7 native.
All independent basis outputs are exactly isolated, native
repeat is exact and JS repeat/partition are exactly identical.
Five invalid JS fixture controls and an invalid native control
are refused. This is a standalone diagnostic profile, not yet
a user-facing export, DAW plugin or physical qualification.
The separately measured TL074 high-frequency and null refusals
are not replaced by this ideal result.

## Checkpoint 660: replayable static browser-compatible host

[Builder](../../scripts/build_ideal_loaded_blend_kernel.py)
emits a deterministic static factory from the exact original
Vult source; it does not evaluate or compile arbitrary code
in the browser. The [runtime](../../web/ideal-loaded-blend-runtime.js)
validates and copies the complete four-input/two-control array
before creating a DSP instance. It rejects missing/sparse/accessor
records, nonfinite or out-of-scope values and invalid partition
lengths, returning no partial result. Actual Node tests
compare 100 basis/control cases to independent loaded-divider
arithmetic and verify exact partition/repeat and isolation.
The generated factory is checked byte-for-byte by Python suite
tests. This is a static runtime only; no browser page, DAW
plugin, or physical model is implied.

## Checkpoint 661: four independent example inputs and local CSV

The shared [scoped CSV utility](../../web/scoped-signal-csv.js)
adds an explicit four-channel numerical fixture with distinct
coherent sine-probe pairs (not a recording or music track).
The [ideal blend adapter](../../web/ideal-loaded-blend-csv.js)
requires the exact four-input ASCII CSV header, explicit
48 kHz, bounded ±0.1 V and two finite electrical controls.
It uses the actual static runtime and returns two outputs,
peak/RMS and two-column CSV; the ideal memoryless kernel has
zero algorithmic latency, not the 64-sample translated-model
latency of other scoped references. This narrower CSV
boundary does not change the generic raw kernel bounds.
Six actual Node tests pass, including prior two- and six-output
reference cases, independent channel isolation, refusal
of incorrect rate/header/control and exact repeat.

## Checkpoint 662: local numerical page and pinned HTTP routes

A separate [numerical page](../../web/ideal-loaded-blend.html)
provides four-input synthetic CSV, independent electrical
controls, confirmed-rate local-file runs and two-output CSV.
The UI invalidates results on control/file/rate changes and
fences asynchronous local reads by a revision counter. No
capture, playback or network file upload is requested.

All five new page/runtime assets are served from exact fixed
paths with pinned SHA-256 bytes. The shared CSV asset pin is
also updated for the CP661 four-channel extension, preserving
the previously served Attenuverter and Bus Driver references.
Actual HTTP tests at both root and prefixed mount and tamper
refusal pass for all three references. The new page is not
yet linked from the catalog pending actual browser interaction
qualification; neither a complete circuit nor a plugin is claimed.

## Checkpoint 663: UI stale-input qualification and browser gate

[Node UI test](../../tests/test_ideal_loaded_blend_ui.cjs)
executes the actual page scripts with simulated DOM controls.
It verifies file/rate authorization, refusal of invalid file
and electrical position, stale asynchronous file cancellation,
then fixture recovery. All five profile suite tests pass.
The [real-browser runner](../../scripts/check_ideal_loaded_blend_browser.cjs)
is registered in the fast static catalog and full Studio
checks, covering root, prefixed and offline/file mounts at
390/1000 px, download parity and invalid-control/file recovery,
stale file cancellation, no capture/playback request, no
post-load network requests and no page errors. The local
Chromium wrapper could not launch: its actual executable
is absent. This checkpoint therefore does not claim real
Chromium results; CI must execute this gate before macro
consolidation. No bypass or alternate unverified browser was
substituted.

## Checkpoint 664: catalog scope and complete archive contract

The explicit bounded numerical page is now linked from the
BMC062 observed-review record on the private candidate.
The record retains its unresolved hardware/source gates,
72 translated-family AC refusals and the requirement for the
real-browser CI gate before integration. It is not counted
as a completely qualified hardware circuit or plugin.
The deterministic catalog package verifier now requires all
five ideal blend page assets, shared CSV utility and original
generic profile/build source in ZIP and TAR. Historical
package receipt expectations retain their original member
sets rather than being rewritten. Nine catalog tests and
six BMC062 tests pass.

## Checkpoint 665: exact private-candidate package validation

[Receipt](../../database/source-revision-audits/ideal-loaded-blend-package-665.json)
binds local ZIP/TAR v0.10.1 packages to exact CP664 commit
`6af1fdf09511d54d61994ebb3629a1f8bd3a2087` and tree
`132ecbc5dad4d42c8fc3f38ac80bc1af58e3f856`.
Two independent package builds are byte-identical;
2689 regular files match across ZIP and TAR. Both regenerate
the exact source catalog offline, including 51 case records,
426 evidence paths and all 18 mandatory members. Five actual
Node tests pass from the extracted TAR without copying
runtime dependencies into the archive. No release, tag or
deployment was published. The real Chromium gate is still
required and physical circuit equivalence is not qualified.

## Checkpoint 666: original source-only download

[Download builder](../../scripts/build_ideal_loaded_blend_source.py)
binds the exact original Vult source to the unchanged CP659
host proof. The deterministic ZIP includes only Circuit.vult,
README, manifest and verification receipt, with pinned size
and SHA-256 per payload member. No binary, manufacturer drawing,
vendor model or hardware certification is present. Actual
Vult compilation succeeds from extracted source. The private
candidate page now offers this source-only download; exact
root/prefixed HTTP downloads and tamper refusal pass. Archive
SHA-256 is `e50cd26d30f6b0db39652181d7c34b7309e41936ba86c5501a0ddb5aecb173fc`.
The current package contract requires the archive and its
builder. The existing real-browser CI gate now additionally
checks the exact download hash. The four-input route is not
a mono plugin and the real browser still requires CI.

## Checkpoint 667: bounded actual native local CSV runner

[Runner](../../scripts/run_ideal_loaded_blend.py) compiles
the exact original generic Vult source and invokes its
four-input/two-output native route. It accepts only a regular
bounded local ASCII CSV with the exact four-input header,
confirmed 48 kHz, ±0.1 V and two electrical fractions. It
validates the complete input before compiling, checks every
native output and publishes the complete output in a new
CSV using atomic no-replace creation. Invalid rate, voltage
and control are refused before compiler invocation, and an
existing output file remains unchanged. Actual native
two-channel isolation and exact arithmetic pass in tests.
The page exposes the command for the complete repository
toolchain, not the source-only ZIP. No audio capture,
plugin binary, device or physical certification is implied.

## Checkpoint 668: actual numerical parity through both entry points

[Diagnostic](../../scripts/check_ideal_loaded_blend_csv_parity.py)
and [receipt](../../database/source-revision-audits/ideal-loaded-blend-csv-parity-668.json)
run the exact shared four-input synthetic CSV through the static
JS adapter and actual compiled native local CSV runner at four
independent electrical position pairs. Each run has 9600 frames
and 76,800 scalar observations per host across four conditions.
All four conditions pass the independent 2 µV bound, with
worst JS/native delta below 6 nV in normalized voltage units.
Output CSV hashes are separately retained; byte identity is not
claimed across floating-point representations. No actual
Chromium interaction or complete hardware model is qualified.
