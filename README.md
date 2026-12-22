# circuit-to-dsp

**[Open Studio](https://circuit2dsp.mdmarinato.dpdns.org/)** · **[Download ZIP 0.9.0](https://github.com/mdmarinato/circuit-to-dsp/releases/download/v0.9.0/circuit2dsp-0.9.0.zip)** · [tar.gz](https://github.com/mdmarinato/circuit-to-dsp/releases/download/v0.9.0/circuit2dsp-0.9.0.tar.gz) · [Release notes](https://github.com/mdmarinato/circuit-to-dsp/releases/tag/v0.9.0) · [Install and verify](docs/install.md) · [SHA-256](https://github.com/mdmarinato/circuit-to-dsp/releases/download/v0.9.0/SHA256SUMS.txt)

[![Check Circuit2DSP](https://github.com/mdmarinato/circuit-to-dsp/actions/workflows/check.yml/badge.svg?branch=main)](https://github.com/mdmarinato/circuit-to-dsp/actions/workflows/check.yml)
[![Latest stable release](https://img.shields.io/github/v/release/mdmarinato/circuit-to-dsp?label=version)](https://github.com/mdmarinato/circuit-to-dsp/releases/latest)
[![Project license, MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)
[![Public Studio](https://github.com/mdmarinato/circuit-to-dsp/actions/workflows/studio.yml/badge.svg?branch=main)](https://github.com/mdmarinato/circuit-to-dsp/actions/workflows/studio.yml)

Turn schematics and netlists into audio DSP. Listen through a circuit, inspect its pins and export supported designs to Vult or C++17.

[![Studio showing an RC low-pass, Inspector and export controls](docs/screens/circuit2dsp.png)](docs/controls.md)

## Quick start

Open **Circuit library → Filters → RC low-pass**, press **Listen** and move the R1 slider. For private designs, [run Studio locally](docs/install.md#run-locally); online conversion sends your design to the server.

## From drawing to sound

[Import and supported formats](docs/import.md) · [Schematic recognition](docs/recognition.md#inspect-a-schematic) · [Local CLI](docs/build.md#automatic-conversion) · [WDF export](docs/controls.md#export-wdf)

## Guides

| I want to… | Go to |
| --- | --- |
| Hear a circuit | [Studio controls](docs/controls.md) · [Play music](docs/controls.md#play-music) · [Monotron AUX](docs/references.md#standalone-monotron-player) |
| Check a design | [Validation and limits](docs/validation.md) · [KiCad pin checks](docs/kicad-audit.md) · [Scan benchmarks](docs/scans.md) |
| Generate audio DSP | [Wave digital filters](docs/engine-study.md) · [Plugins](docs/plugins.md) · [Reference circuits](docs/references.md) |

<a name="bmc011-wave-animator"></a>
<a name="pin-level-audit"></a>

[BMC011 Wave Animator](docs/bmc011.md) · [Pin-level audit](docs/bmc011.md#pin-level-audit) · [All guides](docs/README.md)

## Development

[Build and test](docs/build.md) · [Architecture](docs/architecture.md) · [Symbolic response](docs/symbolic.md) · [Changelog](CHANGELOG.md) · [Roadmap](docs/roadmap.md) · [Deploy and update the VPS](docs/deployment.md#update-an-existing-vps) · [Release files](downloads/README.md)

## Support and security

[Report a bug](https://github.com/mdmarinato/circuit-to-dsp/issues/new?template=bug_report.md) · [Contribute](.github/CONTRIBUTING.md) · [Security and privacy](.github/SECURITY.md)

## Attribution and use

By [mdmarinato](https://github.com/mdmarinato) · [MIT license](LICENSE) · [Vult by Leonardo Laguna Ruiz](https://www.vult-dsp.com/) · [Third-party notices](docs/licenses.md)
