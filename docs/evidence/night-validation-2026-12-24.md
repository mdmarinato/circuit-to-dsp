# Night validation: results and reproduction

This record describes two revisions of Circuit2DSP. The commands are for a
trusted checkout with the dependencies in the [build guide](../build.md).
Run them from the repository root. Do not transfer a result to a different
tree simply because it is on the same branch.

## 1. Full GitHub CI on the frozen candidate

- Clean source commit: `17cd16dfe6d4b4d79b5436b16a063c70d6a255a1`
- Git tree: `d81535c73952648eb40df824cbf5d9f621c004de`
- [Draft PR #106](https://github.com/mdmarinato/circuit-to-dsp/pull/106)
  is for CI evidence, not a merge. The two jobs checked out the clean
  second parent of the temporary workflow commit, not the draft head.
- [Exact CI run](https://github.com/mdmarinato/circuit-to-dsp/actions/runs/51559708560):
  578 Python tests discovered, 575 passed, three optional tests skipped
  (Lcapy, SciPy control, and ChowDSP). All 26 automatic exports passed.
  The separate Factory job passed 39 checks including 18 Chromium checks.
  The [ordinary CI run](https://github.com/mdmarinato/circuit-to-dsp/actions/runs/51559708475)
  passed its two jobs too.

With Chromium installed for the pinned Playwright and a clean checkout
of the exact source, reproduce the two gates separately:

```sh
export CHROMIUM_PATH="$(node -p 'require("playwright").chromium.executablePath()')"
make --jobs=1 --output-sync=target --keep-going verify
evidence="$(mktemp -d)"
python scripts/check_factory_release.py --out "$evidence/factory" --browser chromium
python scripts/verify_factory_receipt.py "$evidence/factory" \
  --commit 17cd16dfe6d4b4d79b5436b16a063c70d6a255a1 \
  --tree d81535c73952648eb40df824cbf5d9f621c004de --browser chromium
```

For the original evidence, download both exact-job artifacts from the run
page. Verify the provider's ZIP digests and each `candidate-identity.txt`.
In the Chromium ZIP, the receipt verifier checks the 38 retained content
digests and requires the recorded engine, clean tree and check results.
It checks integrity and consistency, not independent authenticity. The
original `qualification.json` SHA-256 was
`aad4f569b72f6943f23db288eef2a57044d8e7c77e1717163fd16a7eec976c5d`.

Two optional probes illustrate what this CI result does not imply:

- The [loaded finite inverting amplifier](../owned-loaded-inverting-opamp.md)
  compares compiled Vult, independent ngspice and a closed-form response.
  Run `python -m scripts.check_loaded_inverting_opamp`. The 64 mapped
  comparisons at 48 kHz peaked at 0.000000026 dB and 0.00000023°, while
  ideal infinite gain with the same load differed by up to 33.09°.
  This is a declared linear model, not a measured hardware amplifier.
- The [Ardour 8.12 pilot](ardour-8.12-leveler-session-pilot.md) records how
  Linux Dummy save/reopen verified the exact staged VST3 executable. Host
  enable and disable persisted in four distinct sessions at 44.1 and
  96 kHz. The observations do not establish bypass of the audio signal
  or rendered output in Ardour.

## 2. Later local checks only

Local source commit `564ba09cffccdb5aaac9d8aa44782ad05644165b`, tree
`8ae03c0301f08836c504cb2e31168b8b57f9c4c7`. These changes were not part
of the PR #106 run and have not passed another full or Chromium gate.

```sh
PYTHONPATH="$PWD:$PWD/tests" python -m unittest -v \
  test_native_finite_opamp test_kicad_import test_http_kicad \
  test_leveler_vst3_rate_controls
```

The four modules passed 29 tests. The KiCad regression uses an authored
three-terminal amplifier as the positive case. Adding a declared supply
pin keeps topology available but blocks DSP export and returns an explicit
reason in both HTTP mounts. An extra ordinary input uses the generic
reason. Both refusals retain the stable diagnostic code and produce no
artifact. The Studio status path was checked in source, not rerun in
Chromium for this later revision.

To repeat the actual in-memory VST3 check, use the
[trusted Linux build procedure and version pins](../plugins.md) to obtain
the mono leveler bundle. Set `LEVELER_BUNDLE` to that locally trusted
bundle and `MODULE_SHA256` to its independently recorded module digest.
The tested digest was
`07f7c9e7b73b1f5a10148e1d6d506b93030f38006f174b5cf00498264fcde88c`.

```sh
python scripts/check_leveler_vst3_rate_controls.py \
  --bundle "$LEVELER_BUNDLE" --module-sha256 "$MODULE_SHA256"
```

With Wet/Input/Output at 0.5/0.75/0.625, all 16,384 float32 values
including signed zeros matched bit for bit at 44.1 and 96 kHz for both
31- and 127-frame blocks. The same plugin changed the values at 48 kHz
before and after the bypass cases. The unit controls reject an
always-passthrough plugin and a fake host that erases negative zero.
The real execution used Pedalboard on Linux and emitted numerical JSON
only; it did not render or audition a DAW session. The run retained the
existing DPF teardown warnings.

## Limit of this record

No new hardware acceptance, cross-OS DAW qualification, preview promotion,
merge, release or deployment is implied. Keep source agreement, software
tests, browser checks, DAW state and physical evidence separate.

## 3. Gate 5 broader local verification

The serial Python run used source `5bbd0d08f4e283cc4bc624cdf1c938155b061b7f`
(tree `34076accea50fb02eaefa7238b7a6779a070ceba`), Python 3.12.16 and
libngspice 44.2. Run `make --jobs=1 unit-tests`. Of 587 discovered tests,
585 passed and two optional checks were skipped (Lcapy and the ChowDSP
header). The same serial run also passed the configured recognition,
degraded-scan, RC fidelity, comparison-playback and catalog checks,
including 26/26 automatic exports. The independent scan report blocked
all eight negative controls across both groups, with zero false
acceptances. This command intentionally excludes the full browser run:

```sh
make --jobs=1 --output-sync=target --keep-going \
  unit-tests scan-check fidelity-report comparison-playback-check catalog-check
```

The follow-up tooling commit `3fe24d9` adds
`make studio-import-check` to standard `make verify`, without replacing its
real browser check. The six Node checks passed on Node 24.24.0. An isolated
mutation changed the Studio condition from `if(model.message)` to
`if(model.message && !model.netlist)` in the refusal branch, simulating a
regression that treats a blocked reply carrying graph and netlist as safe to
load. Both inspection-only preservation cases failed as expected; the other
four cases passed. The mutation was not committed. The serial Python source
and the updated tooling revision differ only in documentation and Makefile
registration, not in the Python code or its fixtures.

The [Gate 6 intake record](gate6-measurement-intake-2026-12-24.md)
documents why none of the screened external data earns hardware fidelity
credit. The score remains 5/10 locally, with the remote preview unchanged
by this cycle.
