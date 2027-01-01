# Build and test Circuit2DSP

[Circuit2DSP](../README.md) · [Documentation](README.md)

Use Python 3.12 and Node.js 22 or newer. The reference environment is Debian 13 x86-64. Install Make, Chromium, Tesseract with English data and the ngspice shared library (`libngspice0` on Debian). From the repository root, run the following commands.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements-review.txt
npm ci
make verify
```

The review dependency file additionally pins SciPy and mpmath for
the independent pole/FOH and high-precision nodal verification scripts,
and PyMuPDF for original PDF-linked jack evidence reviews.
These are review dependencies, not dependencies of the deployed runtime
(`requirements.txt` remains separate). The full suite exercises these
checks without optional skips.
Exact historic Filter2 high-factor FIR coefficients are stored with
verified hashes against the original CP429 wire receipt. The independent
Kaiser formula is still recomputed for numerical validation; the compiled
harness never depends on platform-specific final-bit libm behavior.

## Verify and rebuild

Run `CIRCUIT_PREFIX=1 python scripts/check_studio.py` to check the legacy Freeforge path. Use `python .github/check-references.py` in a Git checkout to verify local documentation links.

The Circuit2DSP check requires Playwright for Node, Chromium and the ngspice shared library. Playwright is pinned in package-lock.json. Chromium defaults to `/usr/bin/chromium` and can be set with `CHROMIUM_PATH`. It compares 48 kHz impulse responses from the browser solver and compiled Vult, and checks gain and phase against ngspice for the loaded RC ladder, the three series RLC outputs, the ideal Sallen-Key model, and the isolated Korg branch. See the [48 kHz verification record](https://github.com/mdmarinato/circuit2dsp/blob/v0.1.0/PROJECT.md#circuit2dsp-verification-at-48-khz).

### Studio catalog coverage

Run `make netlist-report` with the verification dependencies installed. The [report](../scripts/report_netlists.py) maps all 15 Studio entries to their checks. It runs the automatic converter on every bundled `.cir` file, two PDFs with independent reference netlists, six additional switch settings and the isolated Monotron branch. Each export must pass its ngspice comparison.

Five reviewed models have separate checks. BMC011 and the differential drive use ngspice, the oscillator uses saved CircuitJS traces, CGS26 uses known input combinations and the Monotron uses PDF parameters, a reviewed template and signal probes. The check also rebuilds the live kernels and compares them to the shipped bundle. These checks do not establish automatic reconstruction of those five circuits or agreement with hardware.

Open `build/verified-netlists.json` locally or download `verification-reports` from CI for source hashes, errors and evidence. An empty suite, a missing verification path or a failed check stops the build.

### Selected numerical preview regression

From a clean checkout, run:

```sh
python -m scripts.check_numeric_preview > /tmp/circuit2dsp-numeric-preview.json
```

This [serial runner](../scripts/check_numeric_preview.py) uses a small explicit
list of numerical, source-inspection, and host-orchestration unit tests. It
reports its exact starting and ending Git identity, test IDs, omissions and
skips. The Python lane rejects WAV reads and writes, and treats a missing
test, a changed checkout, or a skipped selected case as an incomplete check.
It does not run a real DAW, render audio, exercise the browser, or replace
`make verify` or `make factory-check`. A passing receipt is not sufficient to
synchronize a proposed release candidate.

### Other checks

Run `python scripts/compare_coupled.py fixtures/solver/floating_bridge.cir --out build/bridge-probes.json` to [check a three-port diode network](solver-study.md#offline-coupled-solver). This offline diagnostic checks each node before attempting any real-time implementation. It writes a new JSON report and leaves Studio and the Vult export gates unchanged.

Run `make fidelity-report` for electrical measurements only. The default output is `build/rc-fidelity.json`. It measures 10 kΩ and 100 nF RC low-pass and high-pass filters at 48 kHz. It includes analytical responses, compiled Vult, and ngspice at nominal and bilinear-mapped frequencies. A 1% resistance mutation verifies that the comparison detects an implementation change. [Studio upload audit](testing.md#studio-upload-audit)

The CI runs the same `make verify` command. It checks the tracked lab in memory and writes the scan report to `build/degraded-scans.json` by default. Set `SCAN_REPORT` to use a different path.
For AC verification, each reference deck is measured in a separate ngspice worker process so simulator options cannot leak from a previous circuit. See [AC isolation evidence](evidence/spice-ac-isolation-2026-12-30.md).
Use the [fixed corpus comparator](evidence/validation-corpus-replay-comparator-2026-12-30.md) when checking that replayed classifications and recorded source identities survive a revision.
Transient/DC references also run in a fresh process per circuit, keeping the DC sweep and PWL transient in that worker. See [transient isolation evidence](evidence/spice-transient-isolation-2026-12-30.md).

In restricted build environments with a read-only home directory,
KiCad and Fontconfig may fail before evaluating a fixture. Run
`make PYTHON=.venv/bin/python unit-tests-isolated` (or
`verify-isolated` for the full target). This invokes the identical
Make checks with private temporary writable XDG cache, config,
data and state directories, preserves the selected Python and
propagates the original exit code. It does not skip any checks or
change repository or user KiCad settings. Use this only for the
self-contained fixture tests, not for schematics requiring personal
library configuration.


To intentionally regenerate the lab, run `python scripts/build_lab.py --compiler node_modules/.bin/vultc`. The lab build regenerates the tracked `web/monotron.html` using the locked Vult compiler. It links to the official reference PDF and embeds the exact compiler input and generated JavaScript. Playback requires only the HTML and a browser.

## Automatic conversion

For fixed passive networks, [export a verified C++17 WDF header](engine-study.md#circuit2wdf-in-practice) with `--wdf`. It includes native and oversampled 48 kHz processing. Verification needs a C++17 compiler available as `c++` on PATH. If you only need Vult, omit `--wdf` and `--wdf-header`; the CLI still verifies the Vult export.

Run these commands inside the activated environment. Use a new or empty output directory per conversion. The output path itself cannot be a symbolic link. On POSIX, the CLI preserves the permissions of an existing empty directory or asks you to choose a new destination if it cannot preserve ownership.

```sh
python circuit2vult/circuit2vult.py examples/vector_rc.pdf --out build/rc
python circuit2vult/circuit2vult.py examples/diode_clipper.cir --out build/clipper
python circuit2vult/circuit2vult.py examples/diode_ac_coupled.cir --out build/coupled
```

The CLI reads supported vector PDFs, one selectable PDF netlist or a plain component list. It writes `circuit.cir`, `Circuit.vult` and `report.json` together only after the compiled model passes the comparison below. The report preserves the input hash, component values, pin connections, source locations and measured errors. A mismatch returns `failed`. Missing evidence returns `unverified`. Both exit nonzero. Agreement with the extracted circuit alone cannot establish that the drawing was read correctly or that hardware behaves identically.

For the stricter [complete original-source graph gate](source-completeness.md), pass `--require-complete-source`. It currently accepts only exact pinned native CAD or selected repository-authored ideal original text definitions whose entire graphs have independently verified contracts. It refuses an unknown original even if the modeled circuit matches SPICE or a separate netlist. Successful ordinary exports report original-source completeness separately; neither gate establishes physical 1:1 fidelity.

For a separate connectivity check, pass a trusted component netlist with `--reference`. The reader extracts the graph before consulting this file. Each identifier, value, device model and numbered pin must agree. Internal node names may change one-to-one. IN, OUT and ground stay fixed. A scan needs both an unambiguous automatic draft and this independent check. Uncertain labels, broken leads or a disagreement stop the export. Use Studio for manual review.

```sh
python circuit2vult/circuit2vult.py fixtures/raster/high_pass_scan.pdf --reference examples/rc_high_pass.cir --out build/scan
```

For an additional bounded offline R/C implementation cross-check, pass
`--mna-audit` with a plain text netlist containing one or two independent
capacitor states.

```sh
python circuit2vult/circuit2vult.py examples/bridge_rc.cir --mna-audit --out build/rc-audited
```

This opt-in flag requires the existing comparison to pass, then checks
all supported internal node and oriented capacitor probes against ngspice
and the exact product output against an independent MNA kernel. The
`report.json` receipt binds the input and product source. A blocked or
failed extra check prevents export; default behavior is unchanged.
It cannot be combined with WDF, finite op-amp or attenuator options.
See the [scope and limits](evidence/experimental-mna-cli-receipt-2026-12-30.md).
For fixed inductive R/L/C text graphs containing one or two independent
storage elements, the separate mutually exclusive flag
`--mna-audit-rlc` requires direct oriented ngspice inductor-current
checks as well.

```sh
python circuit2vult/circuit2vult.py examples/series_rlc_high_pass.cir --mna-audit-rlc --out build/rlc-audited
```

The R/L/C profile has separate [scope and evidence](evidence/experimental-mna-rlc-cli-receipt-2026-12-30.md).
It does not widen the original R/C flag or change the default CLI.
For the specifically verified three-component series RLC topology,
the separate explicit --mna-kernel-rlc candidate export requires
both the original and alternate product comparison as well as native
float32 and all probe checks.

    python circuit2vult/circuit2vult.py examples/series_rlc_high_pass.cir --mna-kernel-rlc --out build/rlc-native-candidate

See the [candidate scope and receipt](evidence/experimental-mna-series-candidate-cli-2026-12-30.md).
The candidate normalizes its LC states and additionally requires the
[fixed native non-impulse waveform check](evidence/experimental-mna-lc-balance-2026-12-30.md)
before publication. The default export and unrelated profiles do not change.
Verify an MNA audit bundle with the exact profile (rc, rlc, or rlc-kernel):

    python -m scripts.verify_mna_receipt build/rlc-native-candidate --input examples/series_rlc_high_pass.cir --profile rlc-kernel

Optional --remeasure reruns the corresponding software gates. Older
receipts without complex point and waveform witnesses require regeneration;
see [integrity and remeasurement limits](evidence/mna-bundle-verifier-2026-12-30.md).

For a separately checked *numerical correction* of an ideal unity-gain
Sallen-Key low-pass, explicitly request the signed observable realization:

```sh
python circuit2vult/circuit2vult.py examples/sallen_key.cir --signed-sallen-key --out build/sallen-precision
```

The option is restricted to the existing five-component topology in
plain text (at most 64 KiB), fixed 48 kHz. The original checked export
must pass first; the alternate source must then pass the original AC
comparison, an independent exact-literal decimal reference,
65,536-frame compiled JS and native C++ float32 waveforms,
native impulse/tail and wrapper/reset checks. The report binds both
source identities and the input. No fallback artifact is produced
when any extra check fails. The correction compares to independent
references rather than claiming the old rounded source is equivalent.
This is not an MNA export or a change to an existing MNA equivalence
gate. It cannot be combined with the MNA, finite op-amp, WDF or
attenuator options. Some high-Q cases still refuse; the default
and Studio export remain unchanged. See
[scope, replay and limits](evidence/sallen-signed-cli-2026-12-30.md).
Verify a saved signed correction bundle against its original input:

    python -m scripts.verify_sallen_signed_receipt build/sallen-precision --input examples/sallen_key.cir

Add --remeasure to rerun both software gates. This checks local
integrity and optionally behavior, not cryptographic authenticity.
See the [receipt verification limits](evidence/sallen-signed-receipt-integrity-2026-12-30.md).

For an explicitly selected high-Q two-word numerical correction,
use --sallen-two-word direct or --sallen-two-word signed with an
existing ideal unity-gain Sallen-Key text netlist. The exact Q>1
scope, ordinary original gate and all independent per-input limits
are mandatory; there is no automatic fallback between forms.

    python circuit2vult/circuit2vult.py owned.cir --sallen-two-word direct --out build/precision-direct
    python -m scripts.verify_sallen_signed_receipt build/precision-direct --input owned.cir --two-word direct

The verifier must be given the same explicit form. The previous
signed-sallen-key option and default remain unchanged. See
[scope and evidence](evidence/sallen-two-word-cli-2026-12-30.md).

Use explicit stages for experimental block extraction, including `--end vultgen` for the Monotron reference. The SPICE stage generates a deck. Run `circuit2vult/spice.py` with component JSON, net JSON, a destination deck and `--sim` to request a separate simulation. Missing device libraries or a simulation error can block that step.

### Finite op-amp gain and bandwidth

Use `--opamp GAIN GBW_HZ` on a supported negative-feedback network to replace the ideal amplifiers with a single dominant pole. Both parameters apply to every amplifier in the drawing. Omit the option for the existing ideal behavior.

```sh
python circuit2vult/circuit2vult.py examples/sallen_key.cir --opamp 100000 1000000 --out build/finite
```

This example uses 100,000 V/V (100 dB) of open-loop DC gain and a 1 MHz gain-bandwidth product. The open-loop pole is 10 Hz. The solver adds one state per amplifier. The independent ngspice implementation uses a controlled source, an RC pole and an ideal output buffer. See `reference.sp` for the circuit and a nominal sweep. The 64 comparisons in `report.json` use bilinear-mapped frequencies at 48 kHz. They measure implementation agreement. Warping still affects the nominal response near Nyquist.

Keep the report with the export. The component netlist alone does not encode these parameters. This is a linear small-signal approximation with infinite input impedance and zero output impedance. It omits slew, saturation, bias and extra poles. No device parameters are inferred from a part number.

### Native KiCad input and reference checks

To reproduce the full CI pin checks, run `kicad-cli version` and confirm the output starts with `10.` before running `make verify`. KiCad 9.0.2 can import individual schematics but produced pin validation errors on the timer pair fixture during local verification.

The local CLI accepts a trusted, self-contained single-sheet `.kicad_sch` file with `kicad-cli` on PATH (tested with KiCad 9.0.2). You can also use a KiCad XML netlist exported with `kicad-cli sch export netlist --format kicadxml -o circuit.xml circuit.kicad_sch`. Reading that XML needs no local KiCad installation.

```sh
python circuit2vult/circuit2vult.py fixtures/kicad/series_rlc.kicad_sch --out build/native-rlc
python circuit2vult/circuit2vult.py fixtures/kicad/sallen_key.pdf --reference fixtures/kicad/sallen_key.kicad_sch --out build/checked-filter
```

Label the ports IN, OUT and GND (or 0). Supported linear symbols are two-pin R, C and L including their `_Small` variants, plus the explicit three-pin `IdealOpAmp` with output, minus and plus on pins 1, 2 and 3. Use numbered references such as R1 and O1. Native imports retain the original net names by pin under `graph.components[].origin.pin_nets`. Internal labels are mapped to unique solver nodes. Verify that the XML contains the intended assembly. The comparison covers the exported connectivity and values, and cannot account for parts excluded from the export, parasitics or physical device limits.

For diode circuits with fixed resistors and optional capacitors, use numbered references such as D1. Set the KiCad **Value** to an explicit model. Generic `D` accepts DSI, DGE, DSCHOTTKY or DRED. `D_Schottky` requires DSCHOTTKY and `LED` requires DRED. The same rules apply to their `_Small` variants. Both pins must be passive, with pin 1 labeled K and pin 2 labeled A. The converter writes the anode first in SPICE and retains KiCad numbering in the report. Ambiguous polarity and unmatched part numbers block export.

```sh
python circuit2vult/circuit2vult.py fixtures/kicad/diode_clipper.kicad_sch --reference examples/diode_clipper.cir --out build/ki-clipper
python circuit2vult/circuit2vult.py fixtures/kicad/diode_ac_coupled.kicad_sch --reference examples/diode_ac_coupled.cir --out build/ki-coupled
```

The [antiparallel clipper](../fixtures/kicad/diode_clipper.kicad_sch) uses two ideal silicon junctions. Check `measurement` in `report.json` for the 201-point DC sweep and 480 samples of a 1 kHz sine at 48 kHz. These checks use the same 27 °C junction law in Vult and ngspice. They do not characterize a manufactured diode.

The [AC-coupled Schottky fixture](../fixtures/kicad/diode_ac_coupled.kicad_sch) feeds a 220 nF capacitor into a loaded 3.3 kΩ stage. Check `reference.status` for the pin and value match, then `measurement.runs` for both transient comparisons. Replacing 220 nF with 22 nF in the schematic must block export against the original reference.

## Experimental CLI validation

Compare a supported text netlist with its generated Vult model. Use a plain component list or a single `.netlist` block without simulator commands.

```sh
python circuit2vult/validate.py --netlist examples/bridge_rc.cir > bridge-report.json
```

For linear circuits the runner compiles `filter_sample` at 48 kHz, measures an 8,192-sample unit impulse from zero state at setting 1 and compares OUT against ngspice with a unity AC source at IN. It samples 64 logarithmic points from 20 Hz to 20 kHz using the [bilinear frequency map](validation.md#validate-and-export). A pass requires maximum errors of 0.001 dB and 0.01° or less. The JSON includes per-point errors, mapped frequencies and SHA-256 hashes of the normalized netlist, source and compiled code.

For [diode networks](validation.md#diode-networks) the runner uses DC and transient checks for resistive networks. With capacitors it instead requires both zero-state [transient checks](validation.md#reactive-diode-comparison). Run `python circuit2vult/validate.py --netlist examples/diode_clipper.cir` to inspect the peak errors in volts. The reference uses the same explicitly selected ideal junction parameters.

For trusted local builds, `python circuit2vult/validate.py blocks.json vultgen --spice-dir spice` compares each eligible block's existing `.vult` and `.cir` files and writes `vultgen/validation_report.json`. The Vult module must expose the Studio filter interface. The circuit file must follow the same input conventions as the single-netlist command. Cached SPICE traces are ignored. Use one Vult file and one circuit file per block. If the exact block spelling and its lowercase spelling resolve to different files with the same extension, the block is unverified until you remove the unintended file. Missing evidence, unsupported blocks and unsettled impulses remain `unverified`. A measured mismatch is `failed`. Both exit nonzero. Physical hardware needs a separate comparison.

[Repository layout](architecture.md) · [Contributing](../.github/CONTRIBUTING.md)

## Live reference models

After editing a reviewed Vult source, run `python scripts/build_live.py` to regenerate the 48 kHz browser kernels. Run `python scripts/build_library.py` after changing circuit records or the drive deck. Both scripts accept `--check`. The full verification also runs `python scripts/check_drive.py` for the [NPN comparison](validation.md#npn-differential-drive).

## Update the standalone PDF reader

Keep the reader and worker on the same PDF.js release. Compare both cdnjs files with the corresponding files in the official `pdfjs-dist` npm package. Compute each digest with `openssl dgst -sha384 -binary FILE | openssl base64 -A`. Update the URL and both integrity values in `loadPdfReader` in [Studio](../web/circuit-studio.html), then update the [license list](licenses.md). Serve `web/` over loopback, open `/circuit-studio.html` and import [the sample PDF](../examples/loaded_rc_multipage.pdf) twice. The browser check also tests an altered download offline.
