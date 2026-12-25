# Raster review checks with the pinned OpenCV wheel

This record applies to source `56be43ca6f7219a7df10d921b20584e004218cfb`
(tree `23dea973482568cc8956ccdcb50bc08e96837b2a`). It closes a local
dependency blocker, not a release gate. The product and test assertions
were unchanged.

The configured package index did not expose the exact review dependency
during the earlier run. Use the [published PyPI wheel](https://pypi.org/project/opencv-python-headless/5.1.0.95/#files)
for CPython on Linux x86-64 rather than changing the pin or installing a
substitute. The tested wheel was
`opencv_python_headless-5.1.0.95-cp37-abi3-manylinux2014_x86_64.manylinux_2_17_x86_64.whl`.
After downloading it from PyPI, verify the bytes and install it into an
isolated directory. Keep the repository's regular Python and Node
dependencies installed; this command adds only the review wheel.

```sh
wheel=opencv_python_headless-5.1.0.95-cp37-abi3-manylinux2014_x86_64.manylinux_2_17_x86_64.whl
printf '%s  %s\n' 93cc83677f07791a9d3284bb6b9bbf7c2ffcca05aabcee239e68ca4abaf50aa1 "$wheel" | sha256sum -c
review_site=$(mktemp -d)
python -m pip install --no-index --no-deps --target "$review_site" "$wheel"
export PYTHONPATH="$review_site${PYTHONPATH:+:$PYTHONPATH}"
```

The run used Python 3.12.16, NumPy 2.3.5, OpenCV 5.1.0, Tesseract 5.5.0,
Node 24.24.0 and Chromium 143.0.7499.0. From the repository root, the
selected commands were:

```sh
python -m unittest discover -s tests -p test_passive_scan.py
python -m unittest discover -s tests -p test_active_feedback.py
C2DSP_BROWSER=chromium python scripts/check_active_feedback.py
C2DSP_BROWSER=chromium python scripts/check_scan_autofill.py
C2DSP_BROWSER=chromium python scripts/check_rlc_scan_review.py
```

Set `CHROMIUM_PATH` if Chromium is not at the default path. The observed
run added temporary guards against WAV I/O, audio-example generation,
browser media requests and audio playback.

Nine passive-raster and two active-feedback unit tests passed. Chromium
passed 12 combinations: three checks × raster PDF and JPEG × both Studio
mounts (`/` and `/circuit2vult/`).

- Feedback: the normal and swapped Sallen–Key drawings show opposite
  return polarities without altering the active simulation; all eight
  direct raster conversion attempts returned HTTP 422.
- RC: review recovered 10 kΩ and 100 nF, kept export disabled until
  confirmation, then downloaded Vult source identical to the SPICE baseline.
- RLC: the review preserved incomplete labels, showed the rotated crop,
  required correction and confirmation, and downloaded matching Vult.
  All four joined-inductor controls were refused with HTTP 422.

The JPEGs are page-rendered inputs, not camera photos. Negative controls
are not evidence of broader input support. This was a selected
raster/review regression, not a complete Python or Factory run, not an
audio or hardware test, and not sufficient to update the remote preview.
