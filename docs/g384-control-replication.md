# G384 Auto-release replication

This is a follow-up to the [p002 numeric-only bench](g384-control-reference.md).
The preregistered checker preserves that bench's analysis and directional
criterion without refitting its thresholds. It selects settings from the same
hash-pinned CC BY 4.0 Parquet metadata before permitting any CV file path.

| Role | Metadata-selected capture | Ratio | Attack (nominal) | Release |
| --- | --- | ---: | ---: | --- |
| Fixed control | p000 | 2:1 | 0.1 ms | Single, 0.1 s nominal |
| Auto with different attack | p005 | 2:1 | 1 ms | Auto |
| Auto with different ratio | p011 | 4:1 | 0.1 ms | Auto |

```sh
python scripts/check_g384_replication.py /path/to/local/snapshot --metadata-only
python scripts/check_g384_replication.py /path/to/local/snapshot
```

Each pair uses the same 1 kHz carrier, matched on/off levels and 10 ms versus 1 s
duration. The checker reads only six explicitly allowlisted, hash-verified
numeric gain-dB arrays, not original or processed audio. CV-derived event offsets,
baseline, windows and validation follow p002 unchanged. The signed difference
is the long-burst minus short-burst retained fraction, expected to exceed +5
percentage points for each Auto pair. The single-release pair is descriptive,
not assumed to be invariant; its observed contrast is not used as a pass
criterion. Auto-minus-fixed differences are descriptive too: the measured
effective thresholds and makeup differ among these captures, so the comparison
cannot isolate the effects of switching the release mode or ratio.

## Verified observations

The checker exited 0 with the three pinned metadata tables and six numeric CV
files. The matched metadata stimulus levels were −40 dB on / −80 dB off;
all six CV-derived onsets were 0.199546 s. These are not claims of
sample-accurate alignment to the audio.

| Capture | 10 ms retained | 1 s retained | Long minus short |
| --- | ---: | ---: | ---: |
| p000 fixed | 5.070% | 5.311% | +0.241 pp |
| p005 Auto | 8.497% | 67.850% | +59.354 pp |
| p011 Auto | 8.788% | 68.855% | +60.067 pp |

Both Auto captures passed without adjustment; the fixed capture showed a small,
nonzero contrast as observed. This replicates the directional effect on these
two additional settings of the same modified G384 unit; it does not qualify a
second unit, any schematic import, fitted model, plugin, or hardware parity.
