# CircuitJS import route comparison

The published RC.3 (`d5865d4`) and local candidate (`55ed916`) were tested with
the same original CircuitJS bytes and identical requests on both Studio mounts.

| Case | RC.3 plain / typed / CTZ | Candidate plain / typed / CTZ |
| --- | --- | --- |
| RL low-pass | 200 / 422 / 422 | 200 / 200 / 200 |
| RL high-pass | 200 / 422 / 422 | 200 / 200 / 200 |
| RLC notch | 200 / 422 / 422 | 200 / 200 / 200 |
| Bipolar relaxation oscillator | 422 / 422 / 422 | 422 / 422 / 422 |

The passive graphs and Vult source are byte-identical across all new
routes and the RC.3 plain-text path, and the Vult hashes match the earlier
numerical [effect receipt](../../external-holdout-meta/fx-observed.json).
This is a gain in usable file formats, not new circuit coverage or a new
electrical test. Direct typed `/convert` refused all four cases on both
revisions; the distinct bipolar oscillator did not fall through to the
catalog model. A guard makes the replay fail if the preview renderer is
called. No output audio was generated.

## Replay

Acquire the exact upstream files at commit
`dd47cf43a1baa91e2d6ae0f5884ccf0f589989bf` in
[`src/com/lushprojects/circuitjs1/public/circuits`](https://github.com/sharpie7/circuitjs1/tree/dd47cf43a1baa91e2d6ae0f5884ccf0f589989bf/src/com/lushprojects/circuitjs1/public/circuits):
`filt-hipass-l.txt`, `filt-lopass-l.txt`, `notch.txt`, and
`relaxosc.txt`. Keep them outside the checkout. The CTZ requests use
a lossless LZ-String encoding of each exact input, not separately sourced
CTZ files. The comparison script checks the three pre-registered source
digests and the oscillator's pinned Git blob ID before sending requests.

From each exact checkout root, run
`PYTHONPATH=. python /absolute/path/to/record_circuitjs_route_check.py /absolute/path/to/inputs`
with the repository's installed JS packages available. The
[receipt](circuitjs-typed-route-comparison.json) records 48 graph attempts,
24 passive conversions and 32 direct refusals; the source drawings and
generated Vult source are not bundled.
