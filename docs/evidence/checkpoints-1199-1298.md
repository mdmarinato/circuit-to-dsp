# Checkpoints 1199–1298

The new cycle starts at `04161a37523bd184168ed0b955911f6007d890d5`.
See the [previous cycle](checkpoints-1099-1198.md) for the circuit limits.

## CP1199 — verify the public 0.11.0 release

[PR #134](https://github.com/mdmarinato/circuit-to-dsp/pull/134) merged at
`969816aea5f75cf4acdc9dc77ef806f0ac627e50`. The immutable
[tag](https://github.com/mdmarinato/circuit-to-dsp/tree/v0.11.0)
points to that commit. The first publisher stopped before creation because
GitHub included more than 1 MiB of metadata for the merge. [PR #135](https://github.com/mdmarinato/circuit-to-dsp/pull/135)
limited the number of file patches requested and added an explicit retry.
Use that guard or a later reviewed version when verifying this release.

The [successful workflow](https://github.com/mdmarinato/circuit-to-dsp/actions/runs/53196430723)
checked out the tagged source for all three checks. The 2,652 Python tests
included two optional skips. Lcapy and ChowDSP also passed in separate
local runs. The four reference reports matched the previous cycle's
baseline byte for byte on this run. Other runners can emit two last-digit
coefficient changes for `bridge_rc.cir` with OpenBLAS Haswell versus
SkylakeX. Both Vult sources produced the same compiled JavaScript digest.

The [release](https://github.com/mdmarinato/circuit-to-dsp/releases/tag/v0.11.0)
was public, stable and Latest at verification. All four published files
matched two fresh builds. The archives agreed with all 4,086 Git blobs
and the player matched `web/monotron.html`. The published
[manifest](../../downloads/v0.11.0/SHA256SUMS.txt) has SHA-256
`8cf12a5a64984c500f30b7d772414112426eede25e5ece61b9af416ec39031a6`.

From a directory containing the four downloaded assets, run
`sha256sum -c SHA256SUMS.txt`. From the updated main checkout, run
the following with the asset directory in `ASSETS`.

```sh
python scripts/check_release_preflight.py mdmarinato/circuit-to-dsp v0.11.0 969816aea5f75cf4acdc9dc77ef806f0ac627e50 "$ASSETS"
```

The result must be `identical`. [Deployment](../deployment.md) is a separate
operator action. No server or physical measurement is implied.

## CP1200–1201 — bound the BMC077 unloaded carry

The exact integer reduction and independent nodal matrix agree on
the three original endpoint populations. The [step analysis](bmc077-parallel-dac.md#independent-resistance-bounds-for-the-unloaded-ladder)
brackets the first possible nonpositive step to one ppm of imposed
resistor tolerance. All 128 ngspice comparisons passed at 10 nV.
Run `python -m unittest discover -s tests -p 'test_bmc077*.py'` for
the source, stress, witness and compiled checks.

Next, obtain the twelve fitted resistances and simultaneous pin levels
for codes 31 and 32 under a documented load. The fixed-drive proof
cannot qualify varying output levels. Preserve all calibration refusals,
native precision misses and source conflicts.
