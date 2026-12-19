# Install Circuit2DSP 0.7.0

[Circuit2DSP](../README.md) · [Documentation](README.md)

Use [Studio online](https://circuit2dsp.mdmarinato.dpdns.org/) to try a circuit without installing anything. For private files, run the Python service locally.

## Verify the download

Save these three files in the same directory. The archive includes the guides that shipped with v0.7.0. The [online guides](https://github.com/mdmarinato/circuit2dsp/blob/main/docs/README.md) include later documentation corrections.

- [circuit2dsp-0.7.0.tar.gz](https://github.com/mdmarinato/circuit2dsp/releases/download/v0.7.0/circuit2dsp-0.7.0.tar.gz) contains the source, examples and tests.
- [poc-00.html](https://github.com/mdmarinato/circuit2dsp/releases/download/v0.7.0/poc-00.html) is the standalone Monotron Delay behavioral player.
- [SHA256SUMS.txt](https://github.com/mdmarinato/circuit2dsp/releases/download/v0.7.0/SHA256SUMS.txt) lists both hashes.

Run `sha256sum -c SHA256SUMS.txt` on Linux or `shasum -a 256 -c SHA256SUMS.txt` on macOS. Both files should report `OK`. In PowerShell, run `Get-FileHash -Algorithm SHA256 -Path circuit2dsp-0.7.0.tar.gz,poc-00.html` and compare each hash with the corresponding entry. Stop if a hash differs. A [copy of the checksums](../downloads/v0.7.0/SHA256SUMS.txt) is also in the repository.

## Run locally

Use Python 3.12 and Node.js 22 or newer. These commands target a Linux shell. If you already cloned the repository, start in its root and skip the first two lines.

```sh
tar -xzf circuit2dsp-0.7.0.tar.gz
cd circuit2dsp-0.7.0
python3 -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
npm ci --omit=dev
python app.py
```

Open **http://127.0.0.1:3000/**. Select **RC low-pass** and press **Listen**. Check the version in **Circuit library**. Press Ctrl+C in the terminal to stop the service.

## Optional features

For scan proposals, install Tesseract with English language data. Run `python -m pip install -r requirements-review.txt` in the activated environment and restart the service. For passive AC export, install the ngspice shared library (`libngspice0` on Debian). Run `python -m circuit2dsp.spice_runtime` to check it. On Linux x86-64, `python -m circuit2dsp.spice_runtime --prepare` can install a [verified private copy](deployment.md#runtime-dependencies) in the active virtual environment if the system library is unavailable.

For the Monotron pin audit, run `python scripts/prepare_reference.py` to retrieve and verify the official schematic.

The [build guide](build.md) covers the additional tools used by the test suite. The [standalone player](references.md#korg-monotron-delay) needs only a browser after download.
