# BleepSound CD40106 VCO field-review holdout

Frozen before running the comparison: native sheets from
[BleepSound/cd40106_vco](https://github.com/BleepSound/cd40106_vco/tree/6f40484e0270650dfd7ca1640d91a308abf33657)
under the pinned [CC BY-SA 4.0 license](https://github.com/BleepSound/cd40106_vco/blob/6f40484e0270650dfd7ca1640d91a308abf33657/LICENCE).
The project uses a CD40106 oscillator and multiple child sheets. It is a
different publisher and design from the AS3340 regression. The four
unchanged source SHA-256 values are:

| Sheet file | SHA-256 |
| --- | --- |
| `CD40106_VCO.kicad_sch` | `901af3641297098af595153563a8801825c7ccec42abe45771f4d81187e0b847` |
| `Power.kicad_sch` | `985a96400ac2b464398d0f96d938499c27b9a74ce1b58d1f40a2fa6ee427957c` |
| `WaveConverter.kicad_sch` | `da7e61ca3f8c67a974e437c8ec5badc35d9f991f911c6e3a14cec6a5900a9697` |
| `octave_switch.kicad_sch` | `d3cd7c613cc39bfc9933ef25e7952ccff85ea57a5aefdc5cdbfd2719e37fa69f` |

The comparator is frozen at `a8f3cc3bbd6e3c88bd8fda67a8137fb52ab30dd1`.
Export KiCad 10.0.8 XML and two PDFs, normal and without component popups,
from these four unchanged source files. Require all four sheet paths,
exact Poppler/pypdf agreement on field outcomes, pages and hotspot boxes,
at least 80% normal field matches, no conflicts, and zero matches in the
disabled-popups control. Record refusal or an engine disagreement without
adjusting the parser or inputs. This only assesses literal field review,
not electrical topology, conversion, audio, the full Gate 7, or Gate 8.
Do not add any third-party schematic, drawing or netlist to the repository.

## Result

The [receipt](pdf-bleepsound-holdout.json) records all four sheet paths and
exact agreement on all 508 field outcomes and locations across the two
PDF exports. The normal export matched 242/254 (95.3%), with 12 missing
and no conflicts. Disabling popups retained the four sheet paths and
matched 0/254. The earlier reader also matched 242/254 on this design, so
this is independent non-regression evidence for the updated reader, not
a coverage gain on this document. The AS3340 regression remains the
separate demonstration of recovered coverage.

To replay on the three exact exported files, name them `bleepsound.xml`,
`bleepsound.pdf` and `bleepsound-no-popups.pdf` in one directory. From
the repository root:

```sh
python -c 'from pathlib import Path; from scripts.check_pdf_hotspot_engines import check; print(check(Path("exports"), "bleepsound", sheets=4))'
```
