# Licenses and credits

[Circuit2DSP](../README.md) · [Documentation](README.md)

Original Circuit2DSP code is distributed under the MIT license. The historical project name is circuit2vult. Credits and copyright notices remain with their respective authors. Vult, dependencies and reference schematics retain their own terms. [License](../LICENSE) · [Vult by Leonardo Laguna Ruiz](https://www.vult-dsp.com/) · [Dependency licenses](#dependency-licenses)

## Dependency licenses

Original Circuit2DSP code uses the [MIT License](../LICENSE). Before packaging, retain version-specific dependency notices and verify redistribution rights for Korg schematics, their reproductions and external fixtures.

| Project | Use here | License |
| --- | --- | --- |
| [Pedalboard](https://github.com/spotify/pedalboard) | Optional Linux VST3 test host, installed separately | [GPL-3.0](https://github.com/spotify/pedalboard/blob/master/LICENSE) |
| [DISTRHO Plugin Framework](https://github.com/DISTRHO/DPF/tree/4238e1c7f0351bbe488d79f0899c540543ac7583) | Optional local VST3, CLAP and LADSPA builds | [ISC](https://github.com/DISTRHO/DPF/blob/4238e1c7f0351bbe488d79f0899c540543ac7583/LICENSE). Preserve all applicable format and framework notices. |
| Vult, by Leonardo Laguna Ruiz | Locked compiler used for the RC kernels and standalone instrument | MIT. [License distributed with Vult 0.4.15](https://cdn.jsdelivr.net/npm/vult@0.4.15/LICENSE). |
| pdfplumber | PDF text and vector geometry in the Python service | MIT. [Upstream license](https://github.com/jsvine/pdfplumber/blob/stable/LICENSE.txt). |
| NumPy | Numerical routines in the reference extraction and DSP pipeline | BSD-3-Clause for NumPy, with bundled notices for its binary distribution. [Upstream license](https://numpy.org/doc/stable/license.html). |
| OpenCV | Image processing for scan review | Apache-2.0. [OpenCV license](https://github.com/opencv/opencv/blob/5.x/LICENSE) · [Python package and third-party notices](https://github.com/opencv/opencv-python#licensing). |
| ngspice | Electrical checks for reviewed circuits. The optional Linux x86-64 fallback uses [conda-forge ngspice-lib 38](https://anaconda.org/conda-forge/ngspice-lib). No library binary is included in the release. | [ngspice licensing and notices](https://ngspice.sourceforge.io/license.html). |
| Tesseract | Local text recognition for circuit labels | Apache-2.0. [Tesseract license](https://github.com/tesseract-ocr/tesseract/blob/main/LICENSE). |
| RapidOCR and ONNX Runtime | Optional second reading of low-resolution labels | [RapidOCR](https://github.com/RapidAI/RapidOCR/blob/main/LICENSE) uses Apache-2.0. [ONNX Runtime](https://github.com/microsoft/onnxruntime/blob/main/LICENSE) uses MIT. |
| PDF.js | PDF text extraction when Studio is opened as a standalone file | Apache-2.0. [Upstream license](https://github.com/mozilla/pdf.js/blob/master/LICENSE). |
| axe-core | Automated accessibility checks | MPL-2.0. [License](https://github.com/dequelabs/axe-core/blob/v4.10.3/LICENSE). |
| Playwright and Chromium | Browser verification | Playwright is Apache-2.0. Chromium uses a BSD-style license and includes third-party notices. [Playwright license](https://github.com/microsoft/playwright/blob/main/LICENSE) · [Chromium license](https://chromium.googlesource.com/chromium/src/+/main/LICENSE). |
| ngspice | Independent analog response check | Modified BSD with exceptions for individual components. [Upstream license and exceptions](https://github.com/ngspice/ngspice/blob/master/COPYING). |

For distribution, review the license and notice files for the exact installed versions and their transitive dependencies. The Python requirements and npm lockfile identify the direct dependencies used by this repository.

[External recognition benchmarks and source terms](recognition.md#external-drawings) · [CGS26 and Korg references](references.md#korg-monotron-delay)
