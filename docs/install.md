# Install Circuit2DSP

[Circuit2DSP](../README.md) · [Documentation](README.md)

Use [Studio online](https://circuit2dsp.mdmarinato.dpdns.org/) or download [Circuit2DSP 0.11.0](https://github.com/mdmarinato/circuit-to-dsp/releases/tag/v0.11.0). For private files, run the Python service locally.

## Verify the download

Download the [ZIP](https://github.com/mdmarinato/circuit-to-dsp/releases/download/v0.11.0/circuit2dsp-0.11.0.zip) or [tar.gz](https://github.com/mdmarinato/circuit-to-dsp/releases/download/v0.11.0/circuit2dsp-0.11.0.tar.gz) and the [checksum file](https://github.com/mdmarinato/circuit-to-dsp/releases/download/v0.11.0/SHA256SUMS.txt). The two archives contain the same Studio, source, guides and tests. The separate [poc-00.html](https://github.com/mdmarinato/circuit-to-dsp/releases/download/v0.11.0/poc-00.html) opens only the Monotron Delay behavioral player.

In the download folder, run the command for your system. Replace the example filename with the file you downloaded, including `poc-00.html` if you chose the standalone player.

| System | SHA-256 command |
| --- | --- |
| Windows PowerShell | `Get-FileHash -Algorithm SHA256 .\circuit2dsp-0.11.0.zip` |
| Linux | `sha256sum circuit2dsp-0.11.0.tar.gz` |
| macOS | `shasum -a 256 circuit2dsp-0.11.0.tar.gz` |

Compare all 64 hexadecimal digits with the entry for that filename in [SHA256SUMS.txt](https://github.com/mdmarinato/circuit-to-dsp/releases/download/v0.11.0/SHA256SUMS.txt). Uppercase and lowercase letters are equivalent. If the entry is missing or the values differ, stop before opening or extracting the file.

## Try the audio controls

Extract the entire archive. Open `web/circuit-studio.html` in a desktop browser, select **Play music → Groove** and press **Start**. Try [comparing two filters](controls.md#play-music). Keep the adjacent scripts and styles in place. For server-side conversion and Vult export, start the service below.

If your browser restricts local files, run `py -m http.server 8000 --bind 127.0.0.1 --directory web` in PowerShell from the extracted folder. On Linux or macOS use `python3` instead of `py`. Open **http://127.0.0.1:8000/circuit-studio.html** to use the audio controls. Serve the web directory at the root of the static site. Arbitrary nested paths can leave the music worklet unavailable. Press Ctrl+C to stop the server.

## Run locally

For [WDF export](controls.md#export-wdf), launch `app.py`. Opening `web/circuit-studio.html` directly or serving it as a static file hides the service export controls.

Use Python 3.12 and Node.js 22 or newer. These commands target a Linux shell. For the tar.gz download, run the following commands in the download folder.

```sh
tar -xzf circuit2dsp-0.11.0.tar.gz
cd circuit2dsp-0.11.0
```

For the ZIP, open a terminal in the extracted folder containing `app.py`. For a Git checkout, use the repository root. Then start the local service.

```sh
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
