# CLAP protocol: external validator pilot

This is protocol evidence, **not** a complete clean conformance result, a
representative DAW session, or a physical reference result. Two project
bundles were built from model sources on preview commit
a0b2ce08bab6d1dae9559484dd1939e63c1f6927 (tree
61e5e1f419de9501eb4a83f8d03ab243740521c5) on Linux x86-64 using the project's
pinned DPF. The mono Schmitt instrument and feed-forward compressor are the
two tested combinations, not all plugin profiles.

## Repeat locally

Obtain the official Linux x86-64
[clap-validator 0.4.1 release archive](https://github.com/free-audio/clap-validator/releases/tag/0.4.1),
named **clap-validator-0.4.1-127-g152b982-ubuntu-22.04.zip**. Verify the
outer ZIP SHA-256
**49edadcfb407ea0dd946ce418300e853fbd2660fa4b0d00e4f19ff8eef24ad90**
before extracting it in scratch. Its sole inner TAR has a stale 0.3.2
name; the extracted executable reports version 0.4.1 and has SHA-256
**d9a78bfe781719de450bc5013141496eb13e1d9a538c67de1b8d325628670dbf**.

```sh
python scripts/check_clap_protocol.py --validator /path/to/clap-validator \
  --dpf /path/to/pinned/DPF --out /path/to/new-evidence-directory
```

The reproducible runner builds only the two repository fixtures, runs
external subprocess validation and retains both raw JSON and stderr.
It preserves the official **unfiltered** exit status. Its separate
Schmitt diagnostic excludes only the known validator test that divides
by zero; this cannot turn the unfiltered result into a pass. An owned
empty-ID descriptor control must be rejected for malformed metadata,
not merely fail to load. No DAW, editor, playback or hardware is used.

## Observed results

| Run | Success | Optional skips | Warnings | Crash | Exit |
| --- | ---: | ---: | ---: | ---: | ---: |
| Both plugins, unfiltered | 62 | 23 | 2 | 1 | 1 |
| Compressor alone, unfiltered | 32 | 11 | 1 | 0 | 0 |
| Schmitt, exclude exactly param-conversions, diagnostic only | 30 | 12 | 1 | 0 | 0 |

The unfiltered skips cover unavailable preset discovery, float64
processing, optional port layout/activation, note input or dialect where
not implemented, no audio inputs on the instrument, and no automatable
parameters on Schmitt. Each exact reason is preserved in the receipt.
The negative empty-ID descriptor had exit 1 with an explicit empty
descriptor ID diagnostic.

* **One external harness crash.** The direct ABI probe verified zero
  enumerated parameters for Schmitt and three for the compressor.
  The CLAP headers define the callback as an unsigned count with no
  nonzero minimum. [Validator 0.4.1 source](https://github.com/free-audio/clap-validator/blob/152b9823e992d782c5c1fd33bca0295478b919aa/src/tests/plugin_instance/params.rs)
  divides by the list length before handling the empty list, and records
  its own divide-by-zero panic as a crash. There is no justification for
  adding a dummy Schmitt parameter to satisfy that test.
* **Two state warnings, a real remaining blocker.** Both DPF-backed plugins
  can report successful loads for malformed data. A narrow local probe of
  unstructured junk did not change serialized settings; a separate incomplete
  state made the compressor report success while changing Wet. Re-loading
  the complete original state restored it byte for byte. That is a state
  restore correctness issue, not just harmless validator noise. Keep this
  qualification pending. A future correction must validate the whole
  bounded state before applying changes, reject incomplete input without
  altering any values, and accept valid previously saved sessions. This
  pilot changes neither DPF nor plugin behavior.
* **Independent numeric checks, not protocol substitutions.** The test-only
  `--numeric-only` switch of [the Schmitt C99 comparison](../scripts/check_schmitt_plugin.py)
  completed 22 CLAP/C99 comparisons without a demo file. A separate
  compressor check compared the same built CLAP to independently compiled
  generated C99 on 96,000 technical test frames at 48 kHz: maximum
  absolute difference 2.98e-8, with bit-exact 44.1/96 kHz bypass.

The tested Schmitt binary SHA-256 was
**5f829c6c4023fe125fea248c4a9e898986afd33dc7a98e5cc5dacf32d578880f**,
and the compressor binary SHA-256 was
**ca7a2e8e62269520fe0123ea12ba68a02824ae260ab561c7af34072ed2072baa**.
This verifies neither a DAW scanner/session nor a hardware output.
After a protocol fix and a clean rerun, actual DAW load, render,
save/reopen and profile-specific routing/automation remain to be checked
with the [DAW acceptance procedure](factory-daw-acceptance.md).

## Follow-up: atomic legacy state restore

The Schmitt and feed-forward compressor builds now preflight the complete
legacy CLAP state before delegating to the pinned DPF loader. The build
checks the exact upstream CLAP source, applies the guard only in its private
temporary SDK copy, and preserves the original DPF license and plugin IDs.
Guarded builds reject staged or unstaged tracked SDK changes, including
changes reported by Git in initialized submodules. Use a trusted fresh SDK
checkout; this preflight does not audit untracked or ignored input files.
The staging copy skips `.git`, `build`, and `bin`.
The Schmitt's empty state and the compressor's three existing controls use
unchanged save bytes. Other profiles and VST3 are outside this guard.

For local Linux compatibility testing, build both profiles before and after
the guard with the same pinned SDK and input fixtures. Compile the test host
and run it with the old then new CLAP artifact for each profile:

```sh
c++ -std=c++17 -I"$DPF" tests/fixtures/clap_legacy_state.cpp -ldl -o /tmp/c2d-legacy-state
/tmp/c2d-legacy-state "$OLD_CLAP" "$GUARDED_CLAP"
```

The host saves valid legacy state (non-default values on the compressor),
checks every incomplete read and an end-of-stream read error leave state
unchanged, and reopens the complete state using three host read sizes.
This is a numerical/protocol and compatibility check, not a real DAW
session test. The official validator's unfiltered run still fails on its
zero-parameter division bug; the prior state warnings are resolved on the
two tested Linux artifacts. The [official latest tag][validator-latest]
still points to 0.4.1.

[validator-latest]: https://github.com/free-audio/clap-validator/releases/latest
