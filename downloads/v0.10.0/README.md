# Circuit2DSP 0.10.0

Explore the Studio circuit atlas, compare generated audio and review the
connections behind supported synth, compressor, drive and filter examples.
KiCad and SPICE intake now explain more unsupported inputs while preserving
the active circuit. The release also fixes an ngspice output setting that
could break multi-node comparisons after a bias check.

## Verification limits

The CA-72 historical oscillator tracks pitch across 90 simulated points.
Its held timing current still differs from the published simulation.
The Compressor V2 check covers a loaded DC divider only. Neither check
establishes complete conversion of an external instrument. Calibrated
hardware comparisons and broader DAW testing remain open.

[Install and verify](../../docs/install.md) · [Change history](../../CHANGELOG.md)

[Controls](../../docs/controls.md) · [Build](../../docs/build.md)

[ZIP](https://github.com/mdmarinato/circuit-to-dsp/releases/download/v0.10.0/circuit2dsp-0.10.0.zip) ·
[tar.gz](https://github.com/mdmarinato/circuit-to-dsp/releases/download/v0.10.0/circuit2dsp-0.10.0.tar.gz) ·
[SHA-256](https://github.com/mdmarinato/circuit-to-dsp/releases/download/v0.10.0/SHA256SUMS.txt) ·
[Standalone Monotron reference](https://github.com/mdmarinato/circuit-to-dsp/releases/download/v0.10.0/poc-00.html)
