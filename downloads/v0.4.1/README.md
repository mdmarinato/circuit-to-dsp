**[Download Circuit2DSP 0.4.1](https://github.com/mdmarinato/circuit2dsp/releases/download/v0.4.1/circuit2dsp-0.4.1.tar.gz)** · [Install and verify](https://github.com/mdmarinato/circuit2dsp/blob/main/docs/install.md) · [Controls](https://github.com/mdmarinato/circuit2dsp/blob/main/docs/controls.md) · [Build and test](https://github.com/mdmarinato/circuit2dsp/blob/main/docs/build.md)

1. Import a dark PNG or JPEG, select the RC region and mark IN, OUT and ground. Studio detects light linework on a dark field. Confirm the proposed components and wiring before export.
2. All four inverted low-pass and high-pass images matched the reference Vult after confirmation. Both open-wire controls stayed blocked. These tests use synthetic images.
3. Studio smooths sawtooth and square wave edges during playback and comparison. At 3100 Hz and 48 kHz, residual power outside the intended harmonics fell by 15.45 dB and 17.43 dB respectively. The fundamental stayed within 2% of baseline.
4. Regenerate the stimulus WAV before making paired hardware comparisons. The measurements cover the input signal. Nonlinear aliasing and physical circuit fidelity require separate tests.

[Scan evidence](https://github.com/mdmarinato/circuit2dsp/blob/main/docs/scans.md#dark-background-images) · [Audio test](https://github.com/mdmarinato/circuit2dsp/blob/main/docs/validation.md#studio-input-aliasing) · [Roadmap](https://github.com/mdmarinato/circuit2dsp/blob/main/docs/roadmap.md#next-ten-checks)

[Validation and limits](https://github.com/mdmarinato/circuit2dsp/blob/main/docs/validation.md) · [Standalone Monotron Delay player](https://github.com/mdmarinato/circuit2dsp/releases/download/v0.4.1/poc-00.html) · [SHA-256 checksums](https://github.com/mdmarinato/circuit2dsp/releases/download/v0.4.1/SHA256SUMS.txt)
