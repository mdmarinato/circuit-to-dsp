# Licenses and credits

[Circuit2DSP](../README.md) · [Documentation](README.md)

Original Circuit2DSP code is distributed under the MIT license. The historical project name is circuit2vult. Credits and copyright notices remain with their respective authors. Vult, dependencies and reference schematics retain their own terms. [License](../LICENSE) · [Vult by Leonardo Laguna Ruiz](https://www.vult-dsp.com/) · [Dependency licenses](#dependency-licenses)

## Dependency licenses

Original Circuit2DSP code uses the [MIT License](../LICENSE). Before packaging, retain version-specific dependency notices and verify redistribution rights for Korg schematics, their reproductions and external fixtures.

| Project | Use here | License |
| --- | --- | --- |
| Vult, by Leonardo Laguna Ruiz | Locked compiler used for the RC kernels and standalone instrument | MIT. See the license supplied with [the pinned npm package](https://www.npmjs.com/package/vult/v/0.4.15). |
| pdfplumber | PDF text and vector geometry in the Python service | MIT. [Upstream license](https://github.com/jsvine/pdfplumber/blob/stable/LICENSE.txt). |
| NumPy | Numerical routines in the reference extraction and DSP pipeline | BSD-3-Clause for NumPy, with bundled notices for its binary distribution. [Upstream license](https://numpy.org/doc/stable/license.html). |
| PDF.js | PDF text extraction when Studio is opened as a standalone file | Apache-2.0. [Upstream license](https://github.com/mozilla/pdf.js/blob/master/LICENSE). |
| axe-core | Automated accessibility checks | MPL-2.0. [License](https://github.com/dequelabs/axe-core/blob/v4.10.3/LICENSE). |
| Playwright and Chromium | Browser verification | Playwright is Apache-2.0. Chromium uses a BSD-style license and includes third-party notices. [Playwright license](https://github.com/microsoft/playwright/blob/main/LICENSE) · [Chromium license](https://chromium.googlesource.com/chromium/src/+/main/LICENSE). |
| ngspice | Independent analog response check | BSD-style terms for the core, with notices for contributed components. [Upstream licensing](https://ngspice.sourceforge.io/license.html). |

For distribution, review the license and notice files for the exact installed versions and their transitive dependencies. The Python requirements and npm lockfile identify the direct dependencies used by this repository.
