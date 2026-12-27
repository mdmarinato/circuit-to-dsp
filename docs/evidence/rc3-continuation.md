# RC.3 continuation baseline

Development continues from the published
[0.10.0-rc.3 pre-release](https://github.com/mdmarinato/circuit-to-dsp/releases/tag/v0.10.0-rc.3)
source, commit `d5865d4dfeaa397ebf55c5ad6d5518bffef6e251`, tree
`b8dd936a96f8c099ae4ca27c01da339d2c093059`. Do not use the dedicated
[CI-only PR #107](https://github.com/mdmarinato/circuit-to-dsp/pull/107)
wrapper as the product baseline. The release tag and installed stable
version are separate from this development line.

## First follow-up changes

- The [release preflight](release-idempotence-2026-12-24.md) recognizes
  an identical published release without trying to recreate it. A mismatch
  stops publication instead of replacing assets.
- The [external holdout runner](../factory-mvp.md#run-the-frozen-native-text-pilot)
  now reports category counts. An effect-heavy submission cannot claim
  full coverage when every synth or compressor case fails.
- Untouched CircuitJS text with a supported passive topology now opens in
  Studio as `.txt`, `.circuitjs` or compressed `.ctz`. Both mounts return
  the same graph and netlist, and the projected netlist exports to Vult.
  Each typed upload is decoded once with the existing bounded decoder.
  Unsupported saved state and invalid compressed files remain blocked.
  The [RC.3 comparison](circuitjs-typed-route-comparison.md) confirms
  unchanged graphs and Vult output for three existing passive effects.
  If both typed profiles reject a validly decoded drawing, Studio now
  shows the reason from each parser. A passive drawing with saved state
  or an open terminal no longer reports only an oscillator error.
- KiCad PDF review no longer confirms matching fields when the PDF has a
  named revision but the XML is blank. In the frozen flat-hierarchy export,
  clearing only the revision of `/pic_programmer/` blocked 110 previously
  matching fields without changing the other pages. The eight original
  cross-engine reports remain byte-identical. The updated reader also passed
  the [unseen BleepSound field review](pdf-bleepsound-holdout.md). This is
  field review only.

Run both focused suites and the bundled pilot:

```sh
PYTHONPATH=.:tests python -m unittest test_release_preflight test_release test_factory_holdout_runner test_external_holdout_manifest
python scripts/check_factory_holdout.py holdout-frozen/manifest.json
```

The pilot must still refuse full qualification: four matched negatives
are not a substitute for the larger independent cohort. Re-run it with
`--require-full-gate` to check that refusal (exit 1).

For the next candidate, track physical captures, independent PDF/photo
sets, unseen native synth and compressor cases, and real DAW sessions
as separate evidence. The focused tests above do not close those gates
or qualify a new package.
