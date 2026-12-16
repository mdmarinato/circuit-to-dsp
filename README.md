# Circuit2DSP

[![Build and tests](https://github.com/mdmarinato/circuit2dsp/actions/workflows/check.yml/badge.svg?branch=main)](https://github.com/mdmarinato/circuit2dsp/actions/workflows/check.yml)
[![Public Studio](https://github.com/mdmarinato/circuit2dsp/actions/workflows/studio.yml/badge.svg?branch=main)](https://github.com/mdmarinato/circuit2dsp/actions/workflows/studio.yml)

Turn a supported schematic or netlist into Vult DSP. Listen to a circuit, change its components and check the result against a reference model.

**[Open Circuit2DSP Studio](https://circuit2dsp.mdmarinato.dpdns.org/)** · **[Download Circuit2DSP 0.7.0](https://github.com/mdmarinato/circuit2dsp/releases/download/v0.7.0/circuit2dsp-0.7.0.tar.gz)**

[Install and verify](docs/install.md) · [Controls](docs/controls.md) · [Build and test](docs/build.md) · [Release notes](https://github.com/mdmarinato/circuit2dsp/releases/tag/v0.7.0)

## Quick start

1. Open **Circuit library**, choose **Filters → RC low-pass** and press **Listen**.
2. Move the R1 slider to hear the cutoff change. Press **Reset** to restore the original value.
3. Open **[Play music](docs/controls.md#play-music)** and start **Groove**. Switch to **RC high-pass** without stopping the beat. Choose **Hear original** to bypass the circuit, then record a WAV.
4. Choose **Inspector → Validation → Run validation**, then **Export Vult**.

[Build a VST3, CLAP or LADSPA plugin](docs/plugins.md) · [Try a schematic](docs/import.md) · [Compare two settings](docs/validation.md#audit-a-circuit) · [Explore the circuit library](docs/controls.md)

## Verify and contribute

[Development changes](CHANGELOG.md#unreleased) · [Inspect a schematic](docs/recognition.md#inspect-a-schematic) · [Check model coverage](docs/validation.md#verified-coverage) · [Contributing](.github/CONTRIBUTING.md)

<a name="bmc011-wave-animator"></a>
<a name="pin-level-audit"></a>

[BMC011 Wave Animator](docs/bmc011.md) · [Pin-level audit](docs/bmc011.md#pin-level-audit) · [Reference circuits](docs/references.md)

## Support

[Report a bug](https://github.com/mdmarinato/circuit2dsp/issues/new) · [Security and privacy](.github/SECURITY.md) · [Documentation](docs/README.md)

## Attribution and use

Circuit2DSP is an independent project by mdmarinato. [MIT license](LICENSE) · [Vult by Leonardo Laguna Ruiz](https://www.vult-dsp.com/) · [Third-party notices](docs/licenses.md)
