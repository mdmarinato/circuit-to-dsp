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

## External BMC067 source population and full ideal signal diagnostic (checkpoint 171)

The pinned BMC067 official PDF was examined in full rather than only channel 1. The [source audit ledger](../database/circuits/bmc067-inverter/source-audit.json) accounts for 28 observed BOM/drawing positions, all 14 numbered TL074 pins and all ten numbered power connector terminals. The manual provides **conflicting** C3/C4 values: page 2 drawing/text says 0.01 µF and page 3 parts list says 0.1 µF. Neither was silently preferred. The exact jack footprint pin numbers and manufacturer designators of the signal resistors are not shown; the ledger uses descriptive locators and does not invent reference identifiers. The official project page checks found the PDF and drill image, not an accompanying native CAD file. Consequently the complete-source graph gate stays **partial**.

The full four-channel **ideal signal** matrix is now a real simultaneous four-input/four-output compiled Vult tuple prototype, not four unrelated software examples. Each lane uses the drawing's 100 kΩ/100 kΩ inverting stage and 1 kΩ output resistor. The independent SPICE reference retains all 12 signal resistors and four ideal amplifier instances, with four distinct declared loads (10 kΩ, 47 kΩ, 100 kΩ and 1 MΩ) and explicitly plugged ideal sources. Four drive bases × three frequencies × four outputs = 48 AC observations. Both compiled JS and native C++ binary32 tuple callbacks reproduce the independent matrix on eight signed simultaneous input vectors (32 output observations each), including zero, basis cases and independent activations. Preliminary measured maximum ideal source AC difference 1.999e-9 V/V, JS 1.599e-9 V and native binary32 3.540e-8 V; all under the declared 1e-7 bound. An incorrectly routed second channel fails. The native repeated initializations are deterministic; this is a standalone prototype, not a shipping plugin or real TL074 output.

The two documented bypass-capacitor alternatives were also compared in a separate *unloaded ideal supply RC* diagnostic; they are distinguishable and neither is promoted to an as-built value. No power rejection, supply current, noise, finite amplifier dynamics, PCB or hardware measurement is claimed. The [explicit prototype source builder](../circuit2dsp/bmc067.py) requires four valid load assumptions and never bypasses the complete-source gate.

Reproduce `python -m unittest tests.test_bmc067_complete_signal_matrix`. The next gate is actual authoritative complete native information or a separately verified physical pin/BOM audit and measured finite-device behavior. A playable signal prototype with an unresolved source remains a reference, never a complete module or physical 1:1 certificate.


## Conversion-level complete-source gate (checkpoint 172)

The automatic CLI now writes a separate `source_completeness` receipt into each successful conversion report, including the input and projected netlist SHA-256. The new explicit `--require-complete-source` option refuses to publish Vult for an unverified original even if a supplied independent reference matches the modeled circuit. The gate currently recognizes the pinned native bytes for the five authored ideal schematics and external Len Popp attenuator. It rechecks the *same* native export used by the conversion against the independent full-source contract; a changed value, pin, input hash or XML evidence cannot be passed through. All other inputs, including a matching standalone XML contact witness without proof of original native byte identity, remain `unverified` for completeness.

```sh
python circuit2vult/circuit2vult.py fixtures/kicad/rc.kicad_sch --require-complete-source --out build/rc-complete
python circuit2vult/circuit2vult.py /path/to/exact/Attenuator.kicad_sch --attenuator-input J1 --output-load-ohms 100000 --require-complete-source --out build/attenuator-complete
```

Both actual native strict exports passed in the development environment. The external receipt accounts for five source physical components, twelve contacts, two explicit no-connects, three modeled source resistors and two connector boundaries, and marks the fourth modeled resistor as an explicitly declared external load. The ideal authored receipts account for every declared source component and pin. All receipts state that physical fidelity was not run. The CLI flag is opt-in; ordinary valid exports remain available, but do not imply complete original-source certification. The catalog filter remains separate from this CLI gate, and automatic full-source upload gating in the interactive web Studio has not yet been qualified.

## BMC037 whole ideal signal routing (checkpoint 173)

The [source population ledger](../database/circuits/bmc037-follower/source-audit.json) accounts for 36 drawing/BOM positions, the 14 numbered amplifier pins and ten numbered header terminals. The original manual describes the jack-normalisation arrangement, but does not disclose exact physical footprint pin numbers; no complete native pin proof or real TL074 supply/model evidence is invented. The source remains partial.

An explicit [four-input, twelve-output Vult tuple builder](../circuit2dsp/bmc037.py) now executes the previously checked source signal matrix in one actual callback. Each of the eight rooted jack masks executes compiled JS and native binary32 C++ on eight independent signed input vectors, with twelve distinct output observations per vector: 768 observations per implementation. The same independent 20-drive-basis SPICE contact oracle from checkpoint 167 supplies all reference output routes and loads. All eight masks whose first input is floating refuse generation. Wrong-route mutation disagrees, native/JS callback initializations repeat exactly, and the absolute error bound remains 1e-7 V. This is standalone ideal joint output routing, not a shipped plugin, full physical device or complete original-source certificate.

Reproduce `python -m unittest tests.test_bmc037_joint_fanout tests.test_bmc037_normalisation`.

## BMC068 actual simultaneous mixer (checkpoint 174)

The [source population ledger](../database/circuits/bmc068-positive/source-audit.json) accounts for 30 observed drawing/BOM positions, all eight numbered amplifier pins and ten numbered power/header pins. The schematic and text specify two 0.01 µF supply bypass capacitors, but page 3 lists 0.1 µF. Neither value is assumed as the actual fitted component. Physical jack footprint pin numbers and resistor reference designators remain unresolved, so the entire original-source graph stays partial.

The [five-input/two-output tuple generator](../circuit2dsp/bmc068.py) executes all 32 declared input patch masks, including the grounded all-open signal state. Independent SPICE retains the five individual input resistor pairs, both ideal amplifier stages, and two explicitly different external loads (47 kΩ at negative output, 100 kΩ at positive). The 81 basis/idle decks cover three frequencies and both outputs. Nine signed input vectors per mask give 576 measured joint output samples per implementation, including each independently exercised input; actual compiled JS and native binary32 agree with the SPICE basis oracle within 1e-7 V. Reset repeats match; dropped input and sign reversal disagree. An open jack contributes no drive under the declared ideal virtual-ground topology. The catalog remains explicitly mono; the joint model is a standalone prototype, not a physical TL072, plugin or complete original-source certificate.

Reproduce `python -m unittest tests.test_bmc068_joint_mixer` with Vult, Node, ngspice and C++.

## Studio source evidence is bound to the loaded model (checkpoint 175)

The Overview panel now distinguishes the original catalog model with verified complete source graph from partial or unverified circuits. The only initial qualification path is selecting the actual registered library entry and loading its exact catalog netlist without a substituted graph, contact state or attenuator model. A display title, edited netlist, imported XML, equivalent numeric response, or upload metadata cannot establish original source identity.

The UI records the model's ordered component names, device kinds, raw numerical values/models and named ordered terminals. A value or connectivity change invalidates the displayed source evidence; undoing it manually does not requalify the model. A new upload or netlist edit clears the evidence, including refused imports that leave an earlier diagram active. Selecting the original library entry explicitly can restore the original evidence. The status is only a local presentation of the catalog's complete-source proof, not a server-side physical certification or a new arbitrary-upload gate. The strict CLI original-source option remains the separately enforced export gate.

Pure Node regression tests (including identity forgery, changed number, wrong pin, nonlinear model and invalid value), both HTTP mount asset checks, and existing Studio import-control tests passed locally. Real Chromium interactions are included in the Studio browser regression suite; the local launcher still lacks its browser binary, so browser execution is not claimed.

## BMC074 two independent signed affine channels (checkpoint 176)

The [population ledger](../database/circuits/bmc074-positive/source-audit.json) accounts for 36 fitted electrical positions including six off-panel jacks, all 14 named amplifier pins and the four three-terminal potentiometers. The drawing has alternative parallel power connector footprints but the BOM specifies one fitted connector; the fitted choice, exact off-panel jack contacts, resistor designators, finite TL074 and actual control calibration are not certified.

The [joint prototype](../circuit2dsp/bmc074.py) accepts two independent signals and four validated normalised ideal control values, giving four simultaneous signed outputs under explicit symmetric ideal 12 V rails and four declared 100 kΩ loads. All 25 paired attenuation/offset positions per channel were exercised in all 625 two-channel combinations, eight signed stimulus frames each (20,000 output values). Independent loaded-pot SPICE oracle results for each channel are combined only because the ideal reference explicitly supplies independent ideal rail voltages; no shared real-rail behavior is inferred. The compiled JS joint result passed the original 1e-7 V maximum absolute criterion with measured worst error 3.143e-8 V. Invalid controls (including NaN/infinite/out-of-range) refuse the host callback, and swapped channel routing disagrees.

**Native binary32 is not qualified to the same bound.** Actual generated native C++ produced 7,000 out-of-bound outputs out of 20,000, maximum 3.452e-7 V; even the nearest representable binary32 value to the independent oracle misses the strict criterion in 6,200 observations. Printed nine-digit values were round-tripped to actual binary32 before comparison. This is a measured representation/precision limitation, not an invitation to loosen the bound. The pinned Vult compiler rejects `-real double` despite its help wording; no alternative compiler behavior is assumed. Reproduce with `python -m unittest tests.test_bmc074_joint_affine`. A passing regression here includes preservation of the native refusal and distinct JS success, not a native certification.

Checkpoint 177 keeps the generated binary32 refusal and adds a **separate handwritten C++17 IEEE binary64 ideal evaluator**, not a claim that Vult's native compiler supports a double profile. It processes the same 20,000 independently measured SPICE samples, achieving worst error 3.143e-8 V within the unchanged 1e-7 V criterion, and differs from compiled JS by at most 5.330e-14 V. Its host requires explicit four output loads, checks control ranges and finite inputs/results, and leaves all previous output values untouched on invalid controls or overflow. Reinitialization is demonstrated by repeated native runs. This is a standalone native double diagnostic only; the earlier generated binary32 gate remains refused, the complete physical source graph remains partial, and no plugin or measured hardware is promoted. Reproduce `python -m unittest tests.test_bmc074_binary64 tests.test_bmc074_joint_affine`.


## Complete authored ideal text definitions (checkpoint 178)

Five existing authored example netlists were audited byte-for-byte as their own original source definitions. These are not external schematics, native CAD or physical devices. The independently written base-unit component/pin contracts cover all 19 components and 38 defined terminals across the symmetric source examples: [diode bridge arm](../examples/diode_bridge_arm.cir), [loaded RC ladder](../examples/loaded_rc.cir), [RLC band-pass](../examples/series_rlc_band_pass.cir), [RLC high-pass](../examples/series_rlc_high_pass.cir), [variable RC](../examples/variable_rc.cir). Every pinned original passed the actual strict CLI conversion. The source-kind field identifies authored text rather than native or external sources. Altered bytes, missing component and swapped terminal controls refuse.

The variable resistor's original definition is an ideal two-terminal VR1, not a physically identified potentiometer. The generic DSCHOTTKY is not a manufacturer-specific measured device. For RC ladder and variable RC the certification is confined to the exact original nominal netlist; optional contact, capacitor, load and resistance changes invalidate the Studio proof. No new catalog entries are added merely to inflate coverage. The two remaining unassessed references are differential drive and relaxation oscillator; each requires a separate implementation/source-accounting audit.

The complete-source-only filter now includes eleven verified source definitions (one external native graph, five authored native ideal schematics and five authored ideal text definitions). Nine entries stay partial, two unassessed. This is not eleven physically validated devices. Reproduce `python -m unittest tests.test_owned_text_contracts tests.test_complete_source_export`.

## Remaining behavioral references explicitly audited (checkpoint 179)

The two formerly unassessed entries are not silently certified. The [matched-pair drive source ledger](../database/circuits/differential-drive/source-audit.json) pins the exact authored SPICE deck and Vult model, counts all ten source elements and four control/model directives, and identifies omitted explicit supply and collector/emitter/common-mode states, the ideal-beta default rather than the deck's finite BF=1e6, and the separate input clamp. Existing eight SPICE transient cases still pass (both output and collector-difference probes). A checked reduced behavioral model is not the entire projected original source.

The [relaxation oscillator ledger](../database/circuits/relaxation-oscillator/source-audit.json) pins the original compressed CTZ, its actual decoded record digest, and the Vult model. It inventories all 28 records including two amplifiers, five resistors, capacitor, potentiometer, rail, ground, two output probes, twelve explicit wires, simulator header and two scope records. The source includes a capacitor initial-voltage token of 0.001. The compiled Vult model instead implements analytical periodic phase behavior; it does not reproduce an initial-state node-by-node solution of the original CircuitJS graph. The existing saved steady-state comparison was replayed: CircuitJS 40.45512 Hz, compiled Vult 40.586743 Hz, phase-aligned output RMSE 0.073997 V and 0.007756 V. No fresh external browser capture, complete physical node graph or measured hardware is claimed.

Both entries remain partial, bringing all 22 catalog entries to an explicit classification: eleven complete source definitions (one external, five authored ideal native, five authored ideal text) and eleven partial behavioral/source references, no unassessed entries. Reproduce `python -m unittest tests.test_reduced_source_audits`, `python scripts/check_drive.py`, and `node scripts/check_falstad_oscillator.cjs`. This accounts for the coverage boundary; it does not invent a missing proof.
