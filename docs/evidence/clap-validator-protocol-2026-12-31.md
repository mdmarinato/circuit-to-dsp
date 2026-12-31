# Pinned official CLAP validator on owned supported profiles

The [roadmap's protocol check](../roadmap.md) names the official
[CLAP validator 0.4.1 release](https://github.com/free-audio/clap-validator/releases/tag/0.4.1).
Use its published Ubuntu x86-64 archive (from the
[official release assets](https://github.com/free-audio/clap-validator/releases/expanded_assets/0.4.1)),
SHA256
`49edadcfb407ea0dd946ce418300e853fbd2660fa4b0d00e4f19ff8eef24ad90`.
The nested archive has an older version string in its filename;
the actual verified binary reports `clap-validator 0.4.1` and
hashes to
`d9a78bfe781719de450bc5013141496eb13e1d9a538c67de1b8d325628670dbf`.
Tag commit: `152b9823e992d782c5c1fd33bca0295478b919aa`.

The two supported fixtures are the exact locally built Schmitt
instrument and feed-forward compressor mono effect from the
[existing native plugin matrix](local-native-plugin-matrix-2026-12-31.md).
Do not load arbitrary installed plugins. Rebuilds of these
same source fixtures have byte-identical CLAP binaries and
C99 numeric receipts. The validator runs every test out of
process, with no exclusion on the initial population.

| Frozen build | Successful | Optional skips | Failed | Validator crash |
| --- | ---: | ---: | ---: | ---: |
| Feed-forward compressor | 33 | 11 | 0 | 0 |
| Schmitt instrument | 31 | 12 | 0 | 1 |
| Total | 64 | 23 | 0 | 1 |

The full run exits 1; **full validator qualification remains
incomplete**. The Schmitt `param-conversions` subtest reports
“attempt to divide by zero. This is a bug in the validator”.
The separate existing parameterless BMC011 profile reproduces
the identical validator exception on that exact test, while
the existing parameterized compressor succeeds. Explicitly
excluding **only** this named test from the Schmitt population
produces 31 successes and 12 skips, exit 0, with the same
remaining statuses as the full report. The failure is retained
in the full population, not erased by this diagnostic rerun.

Optional skips cover the three preset-discovery tests, three
dynamic audio-port layout/configuration tests, and two float64
audio process tests on both profiles. In addition, the compressor
skips three note-processing tests (no note input), while the
Schmitt skips the two set-parameter tests (no automatable
parameters), denormal-processing test and wildcard-note test.
The complete raw reports retain the validator's reasons.

A separately compiled synthetic control supplies either matching
factory/instance descriptors or deliberately changes only the
instance name. The official `descriptor-consistency` subtest
accepts the positive and refuses the mismatched descriptor with
the expected diagnostic. It is not a product plugin.

Two complete normalized audit reports agree byte-for-byte,
SHA256
`62bf717406d9be258bd03f8fcdbd7633d474d1089e0feef6eb8e2562998d11fa`.
Raw JSON, exit status and stderr for each separate invocation
are preserved. The normalization omits duration fields and
canonicalizes only successful scan-time and denormal timing
prose (the first comparisons revealed these non-reproducible
timings); every other test status/detail is retained. No
required failure is reclassified as success.

The independent compiled-C99 qualification reruns produced
exactly the earlier receipts:

- Compressor: `e6553cf003bea8c4fc47edf92cd6e1ff191c28ea9ae00ce2fef0a3d6544b0d6d`;
  the rebuilt CLAP binary is
  `cd80b92f603202d9fdc53e44b67ff3cd7263185bcc0ba3d9ed7e809b071783b5`.
- Schmitt (numeric only): `e0beeb9f13e5d9a77cb4baaf83fb93bac0c388f906aa25deac8361477a068080`;
  the rebuilt CLAP binary is
  `05b6e40b1eaa49fb8ea7a3ba7d1fd552a02c8963f62b88aa10211ed5bafcbb0d`.

Reproduce using `python -m scripts.check_clap_validator_protocol`
with the pinned SDK, exact validator and compressor/Schmitt/BMC011
binary paths, a new output directory and `--repeat`. Its success
exit means the expected evidence population and independent
controls were reproduced; the report's `full_qualified` remains
false. No production code, parameter schema, stable plugin,
DAW qualification or export was changed to work around the
validator crash. Twelve focused unit tests passed.
