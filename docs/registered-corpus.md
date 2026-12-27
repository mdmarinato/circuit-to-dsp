# Registered real-circuit expansion: three board / drawing pairs and three CAD / PDF pairs

Tested Circuit2DSP `preview/circuit-factory` at `9a140d2448d3c9bb0002d266bb0c35828f846aaa` (tree `f8ebf614e3c852c03d03bf56ea640dcaa56652d8`). These six module families are new relative to the earlier eight paired Barton / CatGirl benchmark. All probing was via the real local Studio HTTP handler. No user input or source asset was uploaded, redistributed, or checked in.

## Result

| Cohort (no manual edits) | Drawing review opened | Photo/CAD review opened | Drawing auto DSP | Photo/CAD auto DSP |
|---|---:|---:|---:|---:|
| Three published schematic pages and three genuine same-project PCB photos | 3/3 | 1/3 | 0/3 | 0/3 |
| Same three pairs, letterboxed to a fixed 1100 × 1100 source canvas (raster PDF vs PNG) | 3/3 | 2/3 | 0/3 | 0/3 |
| Three same-revision Super Synthesis vector PDFs and native DipTrace projects | 3/3 | Not supported | 0/3 | 0/3 |

"Review opened" is HTTP 200 with `needs_review`, not pin accuracy, model generation, or connectivity proof. Automatic DSP means a 200 /convert downloadable export on the original PDF/image; no candidate received that. For native DipTrace, `/circuit-graph` also produced no model. Studio currently excludes `.dch` from its file picker. The direct binary request fell through to an "invalid PDF" message, which describes the parser rather than the user's file.

The original BMC055 board photo was rejected by visual review with a crop prompt, but its letterboxed variant opened review. The same transform did not recover BMC108. This measures intake robustness for one preprocessing variant, not OCR accuracy or a causal improvement from equal dimensions. The pixel-canvas test keeps aspect ratio without enlarging smaller photos; PDF JPEG encoding/render and PNG are not pixel-identical. Physical photographs cannot establish hidden traces, component values, or board-level fidelity.

Separately, the owned KiCad high-pass PDF produced 528 bytes of Vult with status 200, and the owned diode-drive KiCad XML produced a native model and C99 with status 200. Controls verify the running export paths but are not in the real-circuit denominator.

## Sources and pinned provenance

- [Barton BMC055 Sallen-Key VCF](https://www.bartonmusicalcircuits.com/skvcf/documentation.pdf), source manual updated 2018-10-06. Schematic PDF page 2; photograph page 6 xref 35, populated PCB. Same manual, exact silkscreen revision not independently verified. Original master PDF SHA-256 `06828a851f0f6fe94585e790524c90373ffc9e717598b239562d9a19a5bf7e0f`.
- [Barton BMC108 MIDI 2 CV](https://www.bartonmusicalcircuits.com/midi2cv/documentation.pdf), source manual updated 2024-04-13. Schematic PDF page 4; photograph page 7 xref 38, wired PCB. Same manual, exact fabrication revision not independently verified. A PIC performs the module logic; the diagram alone cannot reproduce the firmware. Original master PDF SHA-256 `b4705c2da290f9a8e364a0516e82da7bc700198490a1ea4f9dc263f6280d5025`.
- [Ray Wilson / MFOS Alien Screamer schematic](https://musicfromouterspace.com/analogsynth_new/ALIENSCREAMER/pdf/alienscreamer_schem.pdf), page 1, [board photograph](https://musicfromouterspace.com/analogsynth_new/ALIENSCREAMER/images/pcbmount1.jpg), a **bare PCB mounted on the faceplate**, not a populated circuit or enclosure-only photo. Same official project, not independent evidence of exact fabrication revision. SHA-256 respectively `eb11440ccf2df0b64460e00e31101fd2ad0ec5a6758a646d506f40c271a0f588` and `5d3b5e957c8e9ede177546649b71ed0a11826de34d5bf186fa3c6ad80c293092`.
- [Super Synthesis eurorack](https://github.com/supersynthesis/eurorack/tree/95bfdeef4712208439dd99124231f5c0bdf0751f), source registry `super-synthesis`: EG rev1, TVCA rev3, 2OPFM rev5, matching PDF filenames/native project revisions. The manufacturer's README declares CC0 for its own repository content; do not assume that supersedes separate third-party licenses for bundled datasheets and firmware dependencies. No asset redistribution here.
- Barton and MFOS assets are evaluation only; no redistribution approval assumed. Insets, artwork, new optical character recognition output, and extracted circuit names are not evidence of conversion.

## Reproduce

Run from the repository checkout with all external sources in a private scratch folder. The [recorded results](evidence/registered-corpus-2026-12-23.json) contain hashes and statuses only. Use Python 3 with the repo requirements, review dependencies, PyMuPDF plus Pillow, and Tesseract. The JSON records Python/Pillow/PyMuPDF version and the exact human-visible input/export stages. PDF serialization may assign new document identifiers; verify upstream bytes using the master-file hashes above, not a regenerated PDF fragment's incidental SHA.

```sh
mkdir -p ../private
curl -fLsS https://www.bartonmusicalcircuits.com/skvcf/documentation.pdf -o ../private/skvcf.pdf
curl -fLsS https://www.bartonmusicalcircuits.com/midi2cv/documentation.pdf -o ../private/midi2cv.pdf
curl -fLsS https://musicfromouterspace.com/analogsynth_new/ALIENSCREAMER/pdf/alienscreamer_schem.pdf -o ../private/mfos.pdf
curl -fLsS https://musicfromouterspace.com/analogsynth_new/ALIENSCREAMER/images/pcbmount1.jpg -o ../private/mfos.jpg
git clone https://github.com/supersynthesis/eurorack.git ../private/supersynthesis
git -C ../private/supersynthesis checkout --detach 95bfdeef4712208439dd99124231f5c0bdf0751f
npm ci --ignore-scripts
python scripts/check_registered_corpus.py --assets ../private --out ../registered-corpus.json
```

Run from the repository root since Vult lookup uses that working directory. Install optional PyMuPDF separately in the local review environment. The runner writes only the requested report, never assets. A meaningful follow-on is an authoritative DipTrace export bridge (e.g. author-exported netlist with independently checked contacts), not trying to interpret its binary as PDF or inferring a whole module from a vector PDF.
