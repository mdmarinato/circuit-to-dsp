# G384 control-only benchmark

This is a hardware **gain-control** reference, not an EDA or native export case.
[Thompson and Heilemann's dataset](https://huggingface.co/datasets/bthomp23/SSL_bus_compressor_control_voltage_dataset/commit/64f1aebb431da651fa0792956eade9516fb35ef3)
is CC BY 4.0, commit `64f1aebb431da651fa0792956eade9516fb35ef3`.
Their [paper, section 4](https://arxiv.org/html/2606.18573v1#S4) identifies a serviced
1991 Logic FX G384 with audio VCA control-input trim modifications. Do not generalize
to every stock unit, or count this as topology, plugin or audio parity.

```sh
python scripts/check_g384_control.py /path/to/local/snapshot
python scripts/check_g384_control.py /path/to/local/snapshot --measure
```

Install the optional dependencies `pyarrow`, and for measurement `numpy` and
`scipy`, in an appropriate environment. The metadata mode opens exactly three
pinned Parquet files under `metadata/`; match `release_mode=auto`,
`release_time_nom_sec=null`, ratio 2 and nominal attack 0.1 ms. This selects
p002, not inferred from its name. Join the two 1 kHz bursts (.01 s and 1 s)
to their input definitions; require matched on/off levels and one sample rate.
Measurement mode accepts only the two pinned numeric control files from
`calibration_signals/cv/p002/`. WAV is their storage container: don't play them.
No code path reads audio inputs, processed music or any audio output.

Predeclared directional check: one finite 30 s, 44.1 kHz mono float32 gain-dB
array per capture; a quiet baseline and a sustained .25 dB attenuation identify
the event. Onsets must agree within 5 ms. Align each release from its own
CV-derived onset plus the logged stimulus duration. Compare the mean reduction
after 280–320 ms relative to the same capture's 8–12 ms post-release reduction;
the longer burst must retain over 0.05 more of its initial reduction. The
per-capture normalization deliberately avoids treating a larger initial gain
reduction as evidence of slower release. This is a directional feature, not
sample-accurate alignment, measured time-constant fitting or stock validation.

## Verified result

The pinned snapshot passed both commands. Metadata reports nominal stimulus
levels of −40 dB on and −80 dB off for both bursts. These are stimulus metadata,
not interchangeable with the unit's effective threshold estimate.

| Burst | CV-derived onset | 8–12 ms reduction | 280–320 ms reduction | Fraction retained |
| --- | ---: | ---: | ---: | ---: |
| 10 ms | 0.19955 s | 9.786 dB | 0.858 dB | 8.77% |
| 1 s | 0.19955 s | 11.449 dB | 7.855 dB | 68.61% |

The signed difference was **+59.84 percentage points**, above the predeclared
+5-point gate. Reversing the labels reverses the difference and must fail. An
independent synthetic fixed-rate exponential retained approximately the same
fraction regardless of the burst length and also failed the contrast. Invalid
float64 shape/type and missing attenuation onset were separately rejected.
The measured result is specific to the selected two captures.
