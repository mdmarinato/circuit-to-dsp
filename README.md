# circuit-to-dsp

**[Open Studio](https://circuit2dsp.mdmarinato.dpdns.org/)** · **[Download 0.9.1](https://github.com/mdmarinato/circuit-to-dsp/releases/tag/v0.9.1)** · [ZIP](https://github.com/mdmarinato/circuit-to-dsp/releases/download/v0.9.1/circuit2dsp-0.9.1.zip) · [Source archive](https://github.com/mdmarinato/circuit-to-dsp/releases/download/v0.9.1/circuit2dsp-0.9.1.tar.gz) · [Release notes](https://github.com/mdmarinato/circuit-to-dsp/releases/tag/v0.9.1) · [Install and verify](docs/install.md) · [SHA-256](https://github.com/mdmarinato/circuit-to-dsp/releases/download/v0.9.1/SHA256SUMS.txt)

**[Circuit factory preview 0.10.0-rc.2](https://github.com/mdmarinato/circuit-to-dsp/releases/tag/v0.10.0-rc.2)** · [ZIP](https://github.com/mdmarinato/circuit-to-dsp/releases/download/v0.10.0-rc.2/circuit2dsp-0.10.0-rc.2.zip) · [tar.gz](https://github.com/mdmarinato/circuit-to-dsp/releases/download/v0.10.0-rc.2/circuit2dsp-0.10.0-rc.2.tar.gz) · [SHA-256](https://github.com/mdmarinato/circuit-to-dsp/releases/download/v0.10.0-rc.2/SHA256SUMS.txt)

[![Checks](https://github.com/mdmarinato/circuit-to-dsp/actions/workflows/check.yml/badge.svg?branch=main)](https://github.com/mdmarinato/circuit-to-dsp/actions/workflows/check.yml)
[![Latest release](https://img.shields.io/github/v/release/mdmarinato/circuit-to-dsp?label=version)](https://github.com/mdmarinato/circuit-to-dsp/releases/latest)
[![MIT license](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

Turn electronic schematics and netlists into playable audio DSP. Explore a circuit, inspect its pins, listen to its response, and export supported designs to Vult or C++17.

[![Circuit-to-DSP Studio](docs/screens/circuit2dsp.png)](docs/controls.md)

## Quick start

Open **Circuit library → Filters → RC low-pass**, press **Listen**, and move the R1 slider. For private designs, [run Studio locally](docs/install.md#run-locally); online conversion sends the submitted design to the server.

## Workflow

1. Import a schematic or netlist.
2. Review component recognition and pin mapping.
3. Validate the circuit and inspect its response.
4. Listen, experiment and export supported DSP implementations.

## Guides

| Task | Documentation |
| --- | --- |
| Use Studio and audio controls | [Controls](docs/controls.md) · [Play music](docs/controls.md#play-music) |
| Import and inspect schematics | [Import formats](docs/import.md) · [Recognition](docs/recognition.md) |
| Validate circuit behavior | [Validation](docs/validation.md) · [KiCad pin audit](docs/kicad-audit.md) |
| Generate DSP and plugins | [Wave digital filters](docs/engine-study.md) · [Vult plugins](docs/plugins.md) |
| Review reference circuits and benchmarks | [Reference circuits](docs/references.md) · [Scan benchmarks](docs/scans.md) |
| Build, run and deploy | [Build](docs/build.md) · [Architecture](docs/architecture.md) · [Deployment](docs/deployment.md) |

## Development

[All documentation](docs/README.md) · [Changelog](CHANGELOG.md) · [Roadmap](docs/roadmap.md) · [Contributing](.github/CONTRIBUTING.md)

## Support and security

[Report a bug](https://github.com/mdmarinato/circuit-to-dsp/issues/new?template=bug_report.md) · [Security and privacy](.github/SECURITY.md)

## Credits and license

By [mdmarinato](https://github.com/mdmarinato). Licensed under [MIT](LICENSE). DSP export uses [Vult](https://www.vult-dsp.com/). See [third-party notices](docs/licenses.md).


<a name="bmc011-wave-animator"></a>
<a name="pin-level-audit"></a>
