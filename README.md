# Circuit2DSP

[![Check Circuit2DSP](https://github.com/mdmarinato/circuit2dsp/actions/workflows/check.yml/badge.svg?branch=main)](https://github.com/mdmarinato/circuit2dsp/actions/workflows/check.yml)
[![Latest stable release](https://img.shields.io/github/v/release/mdmarinato/circuit2dsp?label=version)](https://github.com/mdmarinato/circuit2dsp/releases/latest)
[![Project license, MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)
[![Public Studio](https://github.com/mdmarinato/circuit2dsp/actions/workflows/studio.yml/badge.svg?branch=main)](https://github.com/mdmarinato/circuit2dsp/actions/workflows/studio.yml)

Turn a schematic or netlist into audio. Inspect the connections, change component values, listen through the circuit and check the result against a reference.

[Quick start](#quick-start) · [Guides](docs/README.md) · [Developer setup](docs/build.md) · [Contribute](.github/CONTRIBUTING.md) · [Security](.github/SECURITY.md)

**[Open Studio](https://circuit2dsp.mdmarinato.dpdns.org/)** · **[Download Circuit2DSP 0.8.0](https://github.com/mdmarinato/circuit2dsp/releases/tag/v0.8.0)** · [Install and verify](docs/install.md)

[Release files](downloads/README.md) · [ZIP](https://github.com/mdmarinato/circuit2dsp/releases/download/v0.8.0/circuit2dsp-0.8.0.zip) · [tar.gz](https://github.com/mdmarinato/circuit2dsp/releases/download/v0.8.0/circuit2dsp-0.8.0.tar.gz) · [SHA-256](https://github.com/mdmarinato/circuit2dsp/releases/download/v0.8.0/SHA256SUMS.txt)

Compare circuits, isolate bass or drums and record a WAV. The [local CLI](docs/build.md#automatic-conversion) checks supported Vult exports against ngspice and can compare a scan with a KiCad reference.

**WDF export on `main`** · Run the [local service](docs/install.md#run-locally) from a current checkout. Choose **WDF** next to **Export Vult** to [generate a wave digital filter](docs/controls.md#export-wdf) in Vult or C++17. The 0.8.0 archives predate this feature.

**Working with a private design?** [Run Studio locally](docs/install.md#run-locally). Online conversion sends the schematic or netlist to the server.

## Quick start

1. Open **Circuit library**, choose **Filters → RC low-pass** and press **Listen**.
2. Move the R1 slider to hear the cutoff change. Press **Reset** to restore the original value.
3. Open **[Play music](docs/controls.md#play-music)** and start **Groove**. Choose **Drums only** and switch between **A** (RC low-pass) and **B** (RC high-pass). Choose **Hear original** to bypass the circuit, then record a WAV.
4. Choose **Inspector → Validation → Run validation**, then **Export Vult**.

[![Local Studio on main showing an RC low-pass filter, its signal trace, Inspector and Vult and WDF controls](docs/screens/circuit2dsp.png)](docs/controls.md)

## From drawing to sound

The [development CLI](docs/build.md#automatic-conversion) can generate editable Vult and a C++17 wave digital filter for supported fixed passive networks. Both use the same connections and values. After [local setup](docs/build.md), compare a PDF with an independent reference on `main`.

```sh
python circuit2vult/circuit2vult.py examples/vector_rc.pdf --reference examples/rc_low_pass.cir --wdf --out build/checked-rc
```

Inspect the netlist, generated code and measurement report in `build/checked-rc`. Agreement with ngspice does not establish hardware equivalence. [Compare the engines](docs/engine-study.md) · [Validation limits](docs/validation.md)

## Guides

| Task | Guide |
| --- | --- |
| Try a circuit | [Studio controls](docs/controls.md) · [Play music](docs/controls.md#play-music) · [Monotron AUX](docs/references.md#standalone-monotron-player) |
| Convert a file | [Sample files and formats](docs/import.md) · [Inspect a schematic](docs/recognition.md#inspect-a-schematic) |
| Verify the result | [Audit a circuit](docs/validation.md#audit-a-circuit) · [Model coverage](docs/validation.md#verified-coverage) |
| Build a plugin | [VST3, CLAP and LADSPA](docs/plugins.md) |

<a name="bmc011-wave-animator"></a>
<a name="pin-level-audit"></a>

[Reference circuits](docs/references.md) · [BMC011 Wave Animator](docs/bmc011.md) · [Pin-level audit](docs/bmc011.md#pin-level-audit)

## Development

Follow the [build guide](docs/build.md) to install the test dependencies. Run `make verify` for circuit, recognition and browser checks. The following tools track development on `main`. See the [0.8.0 guide](https://github.com/mdmarinato/circuit2dsp/blob/v0.8.0/docs/build.md) for the published version.

| Task | Guide |
| --- | --- |
| Inspect a schematic | [KiCad pin checks](docs/kicad-audit.md) · [Scan benchmarks](docs/scans.md) |
| Compare recognition changes | [Compare two saved reports](docs/architecture.md#compare-two-recognition-runs) |
| Verify a filter | [Symbolic response](docs/symbolic.md) · [Wave digital filter export](docs/engine-study.md) |

[Architecture](docs/architecture.md) · [Changelog](CHANGELOG.md) · [Roadmap](docs/roadmap.md)

[Unreleased changes](CHANGELOG.md#unreleased) · [VPS update](docs/deployment.md#update-an-existing-vps) · [Source history](https://github.com/mdmarinato/circuit2dsp/tags)

## Support and security

[Report a bug](https://github.com/mdmarinato/circuit2dsp/issues/new?template=bug_report.md) · [Contribute](.github/CONTRIBUTING.md) · [Security and privacy](.github/SECURITY.md)

## Attribution and use

Circuit2DSP by [mdmarinato](https://github.com/mdmarinato) · [MIT license](LICENSE) · [Vult by Leonardo Laguna Ruiz](https://www.vult-dsp.com/) · [Third-party notices](docs/licenses.md)
