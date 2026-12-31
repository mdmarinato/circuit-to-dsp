# Complete source graph versus a scoped model

A catalog entry is not a certification merely because its DSP is playable. The library distinguishes a source graph verified against every component/contact of an identified original, a partial source reference, and source completeness not assessed. The **Complete source graph only** filter never means measured physical 1:1. The separate pin audit, simulation, Studio, automatic topology and paired physical gates still govern the `validated` status. A partial or unassessed entry cannot receive that status. Each passing gate must also identify existing repository evidence; a status string or missing evidence file is not sufficient.

## First whole-source pilot: Len Popp Passive Attenuator

This is the existing [external KiCad pilot](factory-real-attenuator.md), now registered as a complete source-graph reference. [Original native CAD](https://github.com/Len42/Synth/blob/df2c9bce0b41f2facde5b948054e239a5dcf9d07/misc/Attenuator/Attenuator.kicad_sch) at revision `df2c9bce0b41f2facde5b948054e239a5dcf9d07`, SHA-256 `ba19951dba0c65584dc760a07a2ba7da532219d5e3850cdfbf3ce727d180230a`. [Author's README](https://github.com/Len42/Synth/blob/df2c9bce0b41f2facde5b948054e239a5dcf9d07/misc/Attenuator/README.md) describes the passive bidirectional design and declares © 2024 Len Popp, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), README SHA-256 `a9469ce24b87357dff4a26de69b36dc88c86496a07833ceba8d87bcb3b1ce208`.

The [minimal contact fixture](../fixtures/len-popp/attenuator-contacts.xml) is an authored reduction of the source's factual values and pin connectivity for offline reproducibility, not the original drawing, complete native CAD or a separate physical circuit. Source cases remain bound to the exact original SHA; no external artwork or recordings are vendored. Every source symbol/contact is accounted for: two WQP-PJ398 jacks (tips, sleeves and explicit unconnected switch contacts), three resistors (R1 10 kΩ, R2 10 kΩ, R3 1.2 kΩ). Four connected nets and two isolated explicit no-connects, twelve contacts in five components. The catalog projection preserves the original three resistors, connector roles and pin-partition evidence; a fourth resistor is explicitly the external assumed load, not an invented source component.

The verified source topology does not imply actual hardware fidelity. Relative resistance tolerance, contact resistance, noise, build correctness, source/load impedances and paired measurements are not established. Both directions assume the two TS plugs are inserted; the catalog's default view uses ideal source and 100 kΩ load.

## Reproduce

```sh
python -m unittest tests.test_source_completeness
python scripts/check_complete_attenuator_source.py --source /path/to/exact/Attenuator.kicad_sch
python scripts/build_library.py --check
make catalog-check
```

The actual pinned original was re-exported with KiCad 10.0.8 and all 12 contacts matched. All six direction/load runs passed the 64-point mapped AC and actual compiled bipolar sample checks; worst sample difference 3.187e-13 V and worst gain error 2.612e-11 dB. The generated XML bytes include incidental exporter metadata and are not the source identity. The full native source SHA remains fixed. No physical result is inferred.

The original-source runner refuses any other schematic hash, exports it with installed KiCad, audits all contacts against the independently specified pin partition, and compares actual compiled Vult for both input jacks and 10 kΩ, 100 kΩ and 1 MΩ loads against an independent netlist and the analytical gain. The offline fixture runs the same converter and negative guards. Missing symbols, missing contacts, extra contacts, changed values, wrong pin identity, connected or malformed no-connects, wrong source digest and changed catalog model must refuse the source-completeness claim.

Checkpoint 169 catalog audit: **33/33 automatic exports** and five separately reviewed models passed across 22 listed references. At that checkpoint one external source graph was verified complete, nine explicitly partial, and twelve unassessed. The Chromium filter/source-link regression is included for CI; no local browser pass is claimed because its executable was absent.

The currently known Barton utilities remain **partial** despite their good software results. A complete source graph for those devices requires all channels, power nets, physical symbol pins and control wiring, and must retain unresolved source/BOM conflicts. No field is filled from guesses.


## Existing authored native designs (checkpoint 170)

Five already-listed repository-authored ideal schematics now have complete native source graphs verified in addition to the external Len Popp design. These are **not five additional external physical circuits**. The original tracked native KiCad files were actually re-exported and converted with independently authored existing text-netlist references; only the exact pinned source values and pin roles are admitted. The catalog now links each original native file rather than a rendered substitute.

| Authored source | Source components | Source contacts | Qualified digital comparison |
| --- | ---: | ---: | --- |
| [RC low-pass](../fixtures/kicad/rc.kicad_sch) | 2 | 4 | max 4.760e-11 dB |
| [RC high-pass](../fixtures/kicad/high_pass.kicad_sch) | 2 | 4 | max 2.310e-11 dB |
| [Series RLC low-pass](../fixtures/kicad/series_rlc.kicad_sch) | 3 | 6 | max 6.695e-10 dB |
| [Ideal Sallen-Key](../fixtures/kicad/sallen_key.kicad_sch) | 5 | 11 | max 2.610e-8 dB |
| [Ideal symmetric diode clipper](../fixtures/kicad/diode_clipper.kicad_sch) | 4 | 8 | max DC 1.529e-7 V and audio 1.529e-7 V |

The ideal Sallen-Key source explicitly declares an IdealOpAmp with only output, minus and plus terminals; it does not represent a physical powered op-amp. The diode model is explicitly generic DSI, not a fabricated manufacturer-specific model. The pin witness verifies the original diode K/A orientation and ideal op-amp numbered pins. No power pin is stripped from a physical source. Together the five source graphs account for 16 components and 33 numbered contacts, with no missing/wrong pins permitted. Wrong-value, missing-contact, changed catalog model and swapped-number controls refuse.

Reproduce `python scripts/check_owned_complete_sources.py` with KiCad installed and `python -m unittest tests.test_owned_source_contracts tests.test_source_completeness` for offline verification. The compact contacts files omit incidental exporter metadata and are independently checked against pinned source hashes. The complete-source filter separately labels authored ideal schematics and the external complete native design; all remain physical-unmeasured references.

Checkpoint 170 catalog audit: **38/38 automatic exports** (including separate stored simulation settings) and all five reviewed models passed. There are still 22 listed entries: six source-complete graphs (five authored ideal examples and one external passive design), nine partial and seven unassessed. This counts graph coverage separately from device-level or physical validation, which remains unmeasured.
