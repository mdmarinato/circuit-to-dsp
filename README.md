# Circuit2DSP

[![Build and tests](https://github.com/mdmarinato/circuit2dsp/actions/workflows/check.yml/badge.svg?branch=main)](https://github.com/mdmarinato/circuit2dsp/actions/workflows/check.yml)
[![Public Studio](https://github.com/mdmarinato/circuit2dsp/actions/workflows/studio.yml/badge.svg?branch=main)](https://github.com/mdmarinato/circuit2dsp/actions/workflows/studio.yml)

Convert supported schematics and netlists into Vult DSP code. Listen to the circuit, change component values and compare the result with a reference model.

**[Open Circuit2DSP Studio](https://circuit2dsp.mdmarinato.dpdns.org/)** · **[Download Circuit2DSP 0.7.0](https://github.com/mdmarinato/circuit2dsp/releases/download/v0.7.0/circuit2dsp-0.7.0.tar.gz)**

[Install and verify](docs/install.md) · [SHA-256](https://github.com/mdmarinato/circuit2dsp/releases/download/v0.7.0/SHA256SUMS.txt)

**Working with a private design?** [Run Studio locally](docs/install.md#run-locally). Online conversion sends the schematic or netlist to the server.

## Quick start

1. Open **Circuit library**, choose **Filters → RC low-pass** and press **Listen**.
2. Move the R1 slider to hear the cutoff change. Press **Reset** to restore the original value.
3. Open **[Play music](docs/controls.md#play-music)** and start **Groove**. Switch to **RC high-pass** without stopping the beat. Choose **Hear original** to bypass the circuit, then record a WAV.
4. Choose **Inspector → Validation → Run validation**, then **Export Vult**.

## Guides

| Task | Guide |
| --- | --- |
| Try a circuit | [Studio controls](docs/controls.md) · [Play music](docs/controls.md#play-music) |
| Convert a file | [Sample files and formats](docs/import.md) · [Inspect a schematic](docs/recognition.md#inspect-a-schematic) |
| Verify the result | [Audit a circuit](docs/validation.md#audit-a-circuit) · [Model coverage](docs/validation.md#verified-coverage) |
| Build a plugin | [VST3, CLAP and LADSPA](docs/plugins.md) |

<a name="bmc011-wave-animator"></a>
<a name="pin-level-audit"></a>

[Reference circuits](docs/references.md) · [BMC011 Wave Animator](docs/bmc011.md) · [Pin-level audit](docs/bmc011.md#pin-level-audit)

## Development

Follow the [build guide](docs/build.md) to install the test dependencies. Run `make verify` for circuit, recognition and browser checks.

[All guides](docs/README.md) · [Architecture](docs/architecture.md) · [Development changes](CHANGELOG.md#unreleased) · [Roadmap](docs/roadmap.md)

[Current release 0.7.0](https://github.com/mdmarinato/circuit2dsp/releases/tag/v0.7.0) · [Historical release 0.3.2](https://github.com/mdmarinato/circuit2dsp/releases/tag/v0.3.2)

## Support and security

[Report a bug](https://github.com/mdmarinato/circuit2dsp/issues/new?template=bug_report.md) · [Contribute](.github/CONTRIBUTING.md) · [Security and privacy](.github/SECURITY.md)

## Attribution and use

Circuit2DSP is an independent project by mdmarinato. [MIT license](LICENSE) · [Vult by Leonardo Laguna Ruiz](https://www.vult-dsp.com/) · [Third-party notices](docs/licenses.md)
