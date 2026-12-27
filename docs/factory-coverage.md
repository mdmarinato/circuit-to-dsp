# Circuit factory coverage gate

Use the case matrix before deciding what the Circuit2DSP release can
promise. Results are separated by form and by the highest stage actually
verified. Upload acceptance, a review preview, and audio export are not
interchangeable.

```sh
python scripts/check_factory_matrix.py --report factory-matrix.json
```

Run from the checkout with the normal app dependencies, KiCad CLI, and a
C99 compiler installed. The harness starts a private loopback service and
uploads the same cases without assigning circuit names. It writes a JSON
report with source hashes and evidence for each case. It does not rewrite
an existing report.

| Input and case type | What the matrix requires |
| --- | --- |
| Text circuits: five profiles, original and blinded value variant | Ten generated WAV/C99 cases. Validate hashes, WAV structure, C99 syntax and the expected change in one electrical parameter. |
| Text circuits: incorrect connections | Five rejections with no DSP result. |
| KiCad XML: diode drive and ideal timer pair | Two WAV/C99 results with native pin agreement; two topology-only results with no DSP and a miswired reset rejected. |
| KiCad XML: RC ladder with one strapped potentiometer | Two Vult results with numbered-pin agreement; true divider and open wiper remain topology-only. |
| KiCad XML: RC filter with noncanonical port names | The unconfirmed upload offers only exact net choices; after confirmation, its Vult source matches the canonical circuit. |
| KiCad-style SPICE: direct exports from the original RC, high-pass and series RLC schematics | Three Vult results, with source SHA and numbered-pin groups checked against OrCAD. Opaque amplifier and diode export lines are refused. |
| Vector PDF: low-pass RC, high-pass RC, series RLC, Sallen-Key | Four checked pin groups against KiCad's OrCAD netlist, with Vult source generated. This test does not audition or run the Vult output. |
| Raster PDF and JPEG: same four underlying drawings in each format | Four review-only results in each. No unattended Studio export. The JPEGs are rendered page images, **not camera photographs**. |
| Open RC connection: matched vector, raster PDF and JPEG negative | None may export. Raster routes may still show a review preview. |

For separate Chromium audio playback/download and native C comparisons,
run `python scripts/check_synth_browser.py` with the Playwright/Chromium
setup described in its tests. For local scan conversion, check the
independent-reference CLI and raster tests separately: a result with a
provided netlist reference does not qualify blind Studio import. Use the
profile-specific oracle scripts for sample-level agreement. This matrix
does not measure hardware, plugin interoperability, or field-photo
conversion rates.

Add `--probe-raster` to score the local OCR draft for each positive raster
case against the native pin data. This is a separate report field, not an
automatic Studio export. Install the optional OpenCV and Tesseract
dependencies first. The report distinguishes a missing dependency
(`not_run`), no draft, a mismatched draft, and an exact pin/value match.

Add `--verify-vult` after installing the locked Node dependencies to
compile the four vector outputs, confirm the exported source matches the
one compiled, and record the generated JavaScript kernel's hash. This
still does not count as browser audition.

The scan autofill regression adds two blinded resistor/capacitor value
variants from the same KiCad pin layout. A rejected full-token OCR
reading can be recovered only when corroborating tight crops all agree
and every pin already has a unique trace. The tool retains conflicting
readings for review. The browser check
`python scripts/check_scan_autofill.py` verifies the suggested fields
and confirms that Vult remains unavailable until approval. These
generated rasters do not demonstrate arbitrary scans or camera photos.

An incomplete OCR result can still be useful without guessing a value.
The optional probe reports **pin match, fields require review** if a
partial circuit with distinct component types matches the native
pin partition. The original RLC diagram falls into this category in
the tested raster PDF and JPEG surrogate. Studio keeps ambiguous
fields blank and orientates their magnified label crops for review.
The browser check `python scripts/check_rlc_scan_review.py` fills known
reference values as a test operator, confirms the export and rejects
the shorted-inductor control. It does not count as automatic conversion.

### Active raster feedback evidence

**Inspect schematic** can highlight the visible output-return path of a
single right-facing amplifier in a supported color drawing. It checks the
printed **+ / −** marks and traces continuous wire ink with the existing
junction/crossing rules. If the signs, color channels or return are not
clear, it does not report a polarity. This feature does **not** read
component values, verify the rest of the circuit, infer a physical op-amp
model, or enable export from the raster.

The authored Sallen-Key normal and swapped-input fixtures are independent
controls. The first returns to **−**; the second returns to **+** even
though its wire routing is unchanged. Both are tested as raster PDF and
JPEG; grayscale, erased sign, and interrupted return controls produce no
feedback claim. Run `python scripts/check_active_feedback.py` to see the
inspection outcome in local Chromium. Prefer a vector PDF or a native
KiCad netlist when available for conversion.

The [idealized two-timer oscillator](factory-timer-pair.md) qualifies a separate
autonomous waveform family with ignored edge timing, not a physical 556 model.

### Local release qualification

Run `make factory-check FACTORY_OUT=build/new-qualification` with KiCad,
ngspice, a C compiler, the locked Node packages, and the optional OCR
dependencies installed. Put evidence outside the checkout or under an
ignored directory such as `build/`. The target records the checked commit,
tree and dirty state before and after the run. A Git error, dirty boundary,
or changed commit/tree fails the receipt even if child checks pass. Git
is queried without repository-local environment overrides and must report
the tested directory as its worktree root. Child checks also receive the
filtered environment. The receipt rejects index flags
that hide tracked files from normal status. A failed source preflight writes a
failed receipt without running child checks; use `make verify` or a focused
script to diagnose a working tree with local changes. An in-checkout evidence
path that cannot be verified as ignored is refused before creating files.
This is an endpoint identity check, not a detector for edits reverted between
the two samples, ignored files, or changes in the installed toolchain.
The target separates failures from missing OCR dependencies and writes
each log, the coverage matrix, and their SHA-256 digests into a fresh folder.
It runs Chromium by default. If needed, set `CHROMIUM_PATH` to a local
executable. For Firefox use the browser installed by the locked Playwright
package (`npx playwright install firefox`), then set
`FACTORY_BROWSER=firefox` or `both`. See
[Playwright browser installation](https://playwright.dev/docs/browsers).
The smoke harness permits programmatic audition in its temporary browser
profile; it never modifies a user's installed browser settings.

If the machine has no usable audio destination, run
`C2DSP_BROWSER=firefox C2DSP_SCHMITT_MODE=offline python scripts/check_synth_browser.py`.
This diagnostic tests the Schmitt upload, downloads, compiled C output and
browser-rendered spectra on both Studio routes. It does not play audio,
test the live keyboard or exercise the compressor, drive and leveler.
Its reports explicitly mark live output untested. The release gate always
requires live and offline checks for each selected browser.

The gate does not fetch third-party reference files, install dependencies,
publish, or certify arbitrary schematics, hardware, a DAW, or production.
The broader `make verify` remains separate. `FACTORY_BROWSER=none`
records software-only qualification rather than a browser pass.

### Isolated Schmitt renderer experiment

The shipped Studio still uses its existing `PeriodicWave` keyboard. The
experimental `schmitt-worklet.mjs` uses the generated instrument's f32
Fourier bytes and the C99 voice's phase, taper and envelope rules. The
loopback harness alone serves these modules. This is not a replacement
live backend, and it does not change preview WAVs or exported C99.

Run `python scripts/check_schmitt_worklet.py --out build/new-worklet-check`
with the local browser and toolchain dependencies from the previous
section. Run it again with `C2DSP_BROWSER=firefox` and another output
directory. Optional `--source fixtures/factory/schmitt-off-center.cir`
checks an asymmetric circuit with different Fourier data. The harness
loads the browser processor on both paths, compiles the actual C from
the same upload and compares full f32 output, including attacks,
retrigger, crossfade, repeated release and reset. An independent FFT
compares pitch and inharmonic residual, and must reject an above-Nyquist
source folded into a nonharmonic bin. No live audio device is used.

A separate local-only preview can wire the deterministic worklet to the
actual keyboard: run `python scripts/serve_schmitt_experiment.py` and open
`http://127.0.0.1:34785/?schmitt=worklet`. Upload one of the two Schmitt
fixtures; press A, overlap A and S, release them, then try a screen key and
Escape. The regular server does not load this experiment. Use the preview's
**Use regular keyboard** link to go back. If the module cannot start on a
working audio context, the preview stays on compatibility audio until
reload; a processor error stops the current note and asks for a new press.

`python scripts/check_schmitt_live.py` instruments the browser's actual
graph in Chromium on both routes. The graph meter proves a digital signal
and checks recovery from delayed, failed, and timed-out initialization,
circuit swap and processor error. It does not measure speaker output or
physical latency. Keep Firefox offline and live-device evidence separate.
