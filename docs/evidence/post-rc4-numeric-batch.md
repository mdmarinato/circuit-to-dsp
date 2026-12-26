# Post-RC4 numerical qualification batch

This batch is separate from the frozen RC4 source and package. The Studio
changes are the post-RC4 import corrections (KiCad connectivity diagnostics,
SPICE dependency handling, terminal `.end`, and explicit `.temp`).
The following additions are tests and observations, not new conversion profiles:

| Evidence | Check | What it does not prove |
| --- | --- | --- |
| [External Altium VCO](external-altium-vco-intake.md) | Hash refusal in the serial lane; original PDFs exercised by a separate read-only replay | Connectivity or a qualified synth |
| [Authored JFET feedthrough](../owned-jfet-dc-bench.md#moving-gate-external-capacitive-feedthrough-holdout) | Both DC polarities and a grounded-bridge negative control | Intrinsic charge, hardware, or a compressor |
| [Authored compressor retrigger](../factory-compressor.md#detector-retrigger-holdout) | 44.1, 48 and 96 kHz held voltages, wrong-edge detector control | An external design, physical response, or a host/plugin pass |

Run `python -m scripts.check_numeric_preview` from a clean checkout.
The receipt binds the exact Git revision and tree and lists excluded media
cases. This selected lane is not the full release qualification. Do not
substitute it for the release's complete browser, audio and plugin checks.
