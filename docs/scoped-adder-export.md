# Experimental scoped Adder export

Checkpoint 299 introduces an explicit opt-in local export for the six-input/two-output Len Popp Precision Adder signal diagnostic. This is **not** a default Studio profile, plugin or complete physical circuit.

The three exact previously verified source/load impedance boundaries are accepted at ±12 or diagnostic ±15 V only, with all six jacks plugged. The 48 kHz host uses 8× internal computation and 64-sample latency. The original full schematic/board, shared rails, indicator circuitry and manufacturer parser refusals remain explicitly separate. No source artwork or vendor model is redistributed.

```sh
python scripts/export_scoped_adder.py --rail 12 --boundary 470 5600 100000 --out build/adder-reference
```

The command requires the exact source fit, stable loaded-port fit and causal-host receipt hashes; validates every one of 48 basis/frequency observations against all four absolute/wire-relative observed criteria, then regenerates the Vult and C++ host. Generated code and harness must match the recorded exact witness; the original compiler identity is preserved. A different compiler is admitted only under the separate exact runtime witness described below. It creates a new complete bundle (Vult, generated C++/headers, compiled local host, support header, README, manifest with file SHA-256), refuses unsupported parameters, altered evidence, compiler/generated identity or exact runtime witness mismatch, and existing destinations. The host's six numeric voltage columns are independent inputs; stdout has two output voltages. The scalar Vult fallback is not the full six-input route. Only fixed small-signal scope is qualified; arbitrary levels and real-time/plugin portability are unverified.

Actual exported local host: all six basis inputs route to their corresponding bus, opposite bus exact zero, repeated captures identical, wire delay exactly 64 samples. Existing destination and forced compile failure refuse without publishing partial bundle. This makes the exact previously verified signal host usable as a **scoped reference**, without increasing full-device or physical certification counts.

Source: [Len Popp's pinned Adder project](https://github.com/Len42/Synth/tree/df2c9bce0b41f2facde5b948054e239a5dcf9d07/modules/Adder), CC BY 4.0, and [source audit](len-adder-source-audit.md). The [boundary host receipt](../database/source-revision-audits/len-adder-boundary-host-224.json) remains the quantitative reference.

## Bounded fixed-rate CSV runner (checkpoint 300)

Use the repository-trusted compiled host directly, without executing an uploaded executable or silently mixing channels. The input must be an ASCII CSV with the exact header `in1,in2,in3,in4,in5,in6`, six finite voltage values each frame, at most 65,536 frames and ±0.1 V per input. Explicit 48 kHz only. This conservative operational bound is not a proof of all possible waveforms.

```sh
python scripts/run_scoped_adder.py --rail 12 --boundary 470 5600 100000 \
  --rate 48000 --input build/input.csv --out build/adder-run
```

The runner compiles trusted exact source and requires the recorded generated/host identity and actual portability witness, then atomically publishes two-column `output.csv` and `report.json` in a new directory. No hidden resampling, normalization, mono substitution or latency removal. The report records exact input/output SHA-256, sample counts, latency and limited scope. Real executable input test routes input 5 to the second output, opposite bus exactly zero, repeat identical. Bad shape/rate/nonfinite/out-of-range input and existing output path refused, with no partial result. No arbitrary-waveform, real-time plugin or physical admission.

## Independent actual runner signal evidence (checkpoint 301)

All six exact supported rail/source/load profiles exercised through the shipped CSV entry point, with six simultaneous independent synthetic inputs and twelve coherent new frequencies. Compare the returned actual output after its documented 64-sample delay against independent translated-vendor AC basis measurements for each intended input. Each input is bounded to 0.05 V peak; 2,048-sample settling and 4,800-sample measurement window at 48 kHz. All 72 active and 72 opposite-output idle comparisons pass unchanged 0.001 dB / 0.05-degree and 1e-8 V/unit gates. Worst active error 0.000470 dB/0.024855 degrees; worst idle 5.72e-9 V/unit. Exact SHA-256 of input/output CSV and compiled host identity for each measured profile. This is actual usable fixed-scope local signal reference evidence, not complete device, real-time plugin, original macro or physical qualification.

[Actual independent scoped runner evidence](../database/source-revision-audits/len-adder-scoped-runner-301.json).

## Exact cross-compiler observation gate (checkpoint 302)

The original Adder host witness was compiled with Debian GCC 14.2.0-19, whereas the repository CI runs Ubuntu 24.04. Requiring the same compiler display line would refuse an otherwise identical computation and block the cross-platform path. Do not erase that original identity or redefine the earlier witness.

Across all six exact profiles, freeze the original generated Vult source and host harness bytes under the existing CP224 hashes. Under the original compiler record actual exact binary64-observation SHA-256 for six independent 2,048-frame basis impulses and six corresponding wire traces (64-sample delay), plus a bounded simultaneous dyadic six-channel stimulus and its actual output; repeated reset is exact. The whole new receipt has a pinned SHA-256 and regenerates byte-identically from the original compiler. Freezing source avoids making different platform polynomial root numerics into an unnoticed coefficient edit.

For both CLI exporter and runner, the generated source, C++ and header/harness identities must still match CP224 exactly. Every compiled executable must then reproduce every pinned observation hash exactly. Record both actual and original compiler identity plus either original-compiler or alternate-compiler exact-witness admission; reject changed code/harness or any trace mismatch. This does **not** imply portability beyond the six fixed witness profiles, actual Ubuntu qualification until CI passes, or arbitrary-waveform/physical equivalence. The local test of the alternate label branch deliberately executes the same original compiler binary and is not evidence of a second compiler. Mandatory actual CI is the next check.

[Exact original compiler source and trace portability witness](../database/source-revision-audits/len-adder-scoped-portability-302.json).

## Deterministic source-only downloadable reference (checkpoint 303)

A separate source archive generator exposes exactly six profile identifiers (two explicitly reviewed rail conditions and three fixed impedance boundaries). Each source archive includes the actual pinned Vult kernel, C++ host harness, minimal repository support header, manifest of file hashes and original compiler/observation witness, and a source-only README. The archive has deterministic timestamps and byte-identical repeated generation; strictly refuses unknown identifiers and cannot contain a compiled executable. No compiler invocation or uploaded data is required for the download.

```sh
python scripts/export_scoped_adder_source.py --profile adder-12-470-5600-100000 --out build/adder-reference-source.zip
```

This prepares a portable **source reference**; a manually compiled copy is not automatically admitted. Use the separately gated exporter/runner for runtime qualification on the actual compiler. No ordinary Studio mono replacement, default DSP, plugin or physical certification.

## Read-only service endpoints (checkpoint 304)

The local service exposes the separate scoped reference population at `GET /studio/scoped-profiles` and the deterministic source-only archive at `GET /studio/scoped-profiles/<exact-profile-id>/source.zip`. Both root and `/circuit2vult` subpath are supported. The endpoint is separate from the playable Studio example list and does not compile, execute, receive user inputs or access a microphone. Metadata and archive require the exact frozen evidence; unknown identifiers or suffixes return 404 and invalid/missing evidence returns a generic 503. Actual root/subpath HTTP tests verify identical bytes, source-only manifest, attachment headers, no compiler invocation and refusal of arbitrary paths. No physical or plugin status change.

## Separate Studio discoverability (checkpoint 305)

The Circuit library now links to a separate scoped joint signal-reference page, not to the ordinary playable example list or the complete-source filter. Both root and subpath service mounts serve the page and script. Six fixed profile options load from the read-only metadata route, with explicit rail, source/load and six-input/two-output labels. The page offers the source-only ZIP and local exporter/runner commands; no browser audio capture, compilation, or upload occurs. Missing or altered metadata and direct local-file viewing fail closed with an explanation; never substitute a playable circuit. Fast JS and actual HTTP checks verify exact IDs, scope validation, malicious/duplicate refusal, both mounts. Real browser interaction remains a separate pending check.

## Offline source references (checkpoint 306)

The extracted package can also open the scoped reference page directly as a local file. Six explicitly generated source-only ZIP assets and the static metadata are produced from the same pinned archive builder, with deterministic contents and required freshness check in the Studio import test. File mode selects validated local metadata and relative archive paths without any network request; service mode still checks the running service's actual metadata and source route. No executable, compilation, playback, microphone or unqualified profile is introduced. Rebuild with python scripts/build_scoped_reference_downloads.py after an admitted source reference change; verify with --check. Fast JS, actual asset freshness and HTTP checks pass.

## Reproducible six-channel input fixture (checkpoint 307)

The scoped page can now generate and download a bounded 0.2 s, 48 kHz CSV of six independent coherent synthetic tones, each ±0.025 V, entirely locally. Explicit button activation only; no microphone or upload, no existing Studio circuit replacement. The fast JS check confirms exactly 9,600 frames and six bounded, deterministic columns. The actual JS-generated fixture was passed through the trusted local CSV runner: two correct frame-aligned output observations, 64-sample latency, all six intended tones in their respective buses, opposite-bus spectral amplitudes below the explicit fixture check. Not a new analog or hardware certification.

## Profile-specific actual evidence in the selector (checkpoint 308)

The read-only scoped inventory and source-only archives now include a separately digest-pinned CP301 sustained runner summary for the selected fixed boundary. Exactly 12 active and 12 idle actual synthetic observations must be present with matching original host identity, all passing unchanged gain/phase/idle gates. No aggregate claim from another load, no inference from the profile title. The page displays each selected profile's actual active/idle counts, worst gain/phase/idle values and hardware-unmeasured limitation; invalid or over-limit evidence refuses selection, including offline. Static archives/inventory regenerated and verified. This exposes the measured usable signal reference without promoting a full-source or physical certificate.

## Local numerical joint runtime (checkpoint 309)

Six exact Vult JS factory definitions generated from the pinned scoped sources; fixed recorded 8× FIR taps, no runtime evaluation of uploaded code. The browser-compatible numerical host processes exactly six bounded voltage inputs and two output observations at 48 kHz, retaining 64-sample causal delay and per-channel state. It rejects unsupported identifiers, wrong shapes, nonfinite/out-of-bound voltages and incorrect block partitions. Actual compiled JS tests all six fixed profiles, all six impulse drivers, opposite bus exact zero, block partition/repeat exact and wire peak at 64 samples. Independent earlier causal JS/polyphase oracle compared on a simultaneous bounded deterministic sequence for all six profiles, agreement below 1e-12 V. This is numerical runtime coverage in Node, not yet user-facing browser exercise or audio playback, native plugin, complete circuit or physical certification.

## Independent actual JavaScript signal qualification (checkpoint 310)

The browser-compatible local joint runtime was executed in Node against independently measured translated-vendor AC at twelve new coherent synthetic tone frequencies across six simultaneous inputs, all six fixed profiles. Input peaks below 0.041 V, no music or external data. Actual JS host outputs, explicit 64-sample delay compensation, 72/72 active and 72/72 opposite-bus idle observations pass unchanged strict gates. Worst gain/phase 0.000270 dB/0.023694 degrees and opposite-bus idle below 9.62e-14 V/unit. Actual repeat reset and 1/7/31/rest block partition exact. The offline bank now reads the exact original host FIR literals from the pinned witness rather than regenerating transcendental taps per platform. This is a qualified browser-compatible numerical reference in Node; real browser interaction, real-time use, actual device and physical validation remain separate.

[Actual independent JavaScript joint runtime receipt](../database/source-revision-audits/len-adder-scoped-js-runtime-310.json).

### Local numerical fixture

The separate scoped reference page now runs the exact fixed JavaScript bank locally for
the same six independent synthetic 0.2-second, 48 kHz input columns that it can download.
It reports two distinct peak/RMS voltage values and exports the complete two-column
output CSV with all 9,600 sample frames and the original 64-sample latency retained.
A profile change or failure invalidates the previous output. No audio context, capture,
upload, live plugin, hardware measurement, or full-circuit qualification is implied.
The actual six-profile numerical fixture, reproducibility, and both HTTP mount routes
are tested by Node and Python; real browser interaction is a separate validation gate.

The page also accepts a local plain ASCII numeric CSV with exactly the documented header.
The operator explicitly confirms 48 kHz, accepts the six independent voltage columns,
and selects the file. The local parser refuses quoted, non-numeric, non-ASCII,
incomplete, over-length or out-of-bound inputs, rather than attempting conversion.
An 8 MiB/65,536 frame cap applies before processing. The file bytes never leave the page;
changing the file, profile or rate confirmation invalidates previous or pending results.
Arbitrary input remains a fixed-scope numerical calculation, not a new qualification.

The mandatory Studio browser check now includes the scoped page at HTTP root,
the prefixed HTTP mount and the standalone local file (390 and 1,000 px).
It checks the actual fixture and selected-file exports, profile change, input
refusal/recovery, absence of outbound HTTP after initial load and no capture.
A fast VM control-flow test verifies late file-read invalidation independently.
The local Chromium binary is unavailable here; browser execution remains pending
the actual CI gate, distinct from the passing Node control-flow test.
