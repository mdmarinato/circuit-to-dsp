# External schematic research and test bank

The [registered source list](../database/schematic-sources.json) says **where
to look**. The [test bank](../database/schematic-test-cases.json) says
**which design, which input, what has actually happened, and what should
pass or fail next**. The [input matrix](input-matrix.md) maps the input
formats to internal examples, checks and applications. None of these
records changes the Studio catalog or automatically enables a model.

## Browse and reproduce

From the repository root:

```sh
python scripts/check_schematic_test_cases.py
python scripts/check_schematic_test_cases.py --source bent-wavefield --json
python scripts/check_schematic_test_cases.py --format photo --state observed_review
python scripts/catalog_schematic_sources.py --depth 2 --pages-per-source 32 --out build/source-links-new.json
```

Create the output parent first. The last command is **metadata discovery**:
it reads public index pages within a documented depth and budget and lists
selected file links. For the two GitHub sources it reads the resolved
default-branch tree metadata. It includes an Elby author/manufacturer
index as an additional cross-check under CGS. It does not download linked
schematics, photos, archives, firmware or audio, bypass robots restrictions
or treat navigation, aliases and board revisions as independent circuits.
A blocked request, unvisited link or archive is not an inspected example.
Use the pinned case revision, not the crawling date, when reproducing a test.

The [2026-12-23 discovery summary](../database/discovery/2026-12-23-summary.json)
and the [complete link snapshot](../database/discovery/2026-12-23.json.gz)
retain this bounded run. Read the snapshot with Python's `gzip.open` or
`gzip -dc`. It covered all eight registered sources: 162 public HTML
pages (including the Elby cross-check), two GitHub trees, 995 candidate page
links and 2,100 asset links/tree entries. Those counts are **links within
their discovery indexes**, not uniquely verified circuits, rights grants,
or downloaded assets. The separately curated bank contains 22 cases.
Depth/budget and robots limits are recorded; the snapshot is not a claim
that every page or archive member on every site was visited.

Case states:

- **known_profile:** a previously qualified reference or exact known-file
  lookup, not new automatic reconstruction from this external file.
- **observed_review:** inspection, a review candidate or native topology,
  with no new model export proved.
- **observed_blocked:** a concrete stated stage was refused.
- **planned:** primary-source evidence was examined, but the DSP test is
  not yet executed. The next gate is a proposal, not a passing result.

Files from publishers stay outside the source tree unless there is a
separate item-level permission and replication decision. Public download,
an open-source claim for a different revision, and a model-maker's
datasheet do not grant redistribution rights. Record source path/hash,
page and module revision. A derived PDF or resized image is another
representation of the same design, not another independent circuit.
Avoid evaluating a design in both development and blind-test splits.

## Source coverage and prototype priorities

| Registered source | Strong test or prototype candidate | Gate before a plugin/emulator claim |
| --- | --- | --- |
| Barton Musical Circuits | BMC011 known nominal model is closest to a Monotron-style controllable effects panel. BMC037, BMC067, BMC068 and BMC074 now have [six scoped ideal utility references](source-catalog-scoped-utilities.md), with full modules still pending. | BMC011 independent probe, control and recall checks; for BMC074 verify states, polarity, input/output load and PV/CV scale before separate SPICE or physical measurements. |
| Haralds Werk | VCO IV revisions for inspection/boundaries; Quad Precision Adder for a separately defined two-input stage. | Distinguish revisions and main/adder boards. Confirm stage topology, component models or ideal sums and proper source/load. Author's private-use terms limit reuse. |
| CatGirl Synth | CGS26 as a reference lookup control; CGS304 v3 mixer as an ideal staged model candidate. | Preserve CGS04/CGS304 revision distinction; compare each input, feedback polarity, stages and fitted options; no photo-derived netlist. Respect published rights restrictions. |
| Super Synthesis Eurorack | TVCA rev3 is the strongest conditional active plugin candidate; EG for envelope behavior; 2OPFM for a firmware-aware emulator. | Obtain a matching DipTrace netlist/export and verified model conditions. TVCA needs an OTA and CV reference. 2OPFM also needs a proven firmware/ADC/DAC mapping and separate rights for vendor dependencies. |
| MFOS Alien Screamer | Divide the proposed emulator into VCO, comparator/reset, and speaker versus switched line path. | Compare the 2012 source to any CAD adaptation before using it. Define device models and controlled outputs; site use and third-party CAD permissions differ. |
| Eddy Bergman | Four-sheet VCO Maximus CAD is a strong native-intake boundary; #69 Sub-Oscillator is a smaller logic-clock candidate. | Explicit stage boundaries, verified hierarchy or authoritative exports, AS3340 tuning/shape/controls, or verified switch-state pulse behavior for #69. |
| Bent Wavefield | Atari Punk Console input/timing stages; Baby8 clock/reset/sequence emulator. | Reconcile published XML and fresh KiCad files, pin roles, exact values and loads. Check real LM555/CD4017 timing; do not swap in the ideal timer to qualify the whole module. |
| Thomas Henry VCO-1 | Original two-page design as revision and OCR control; tuning prototype only after full scope approval. | Both original PDFs are raster. Require a trusted graph and CA3080/rail/temperature behavior. Later Eagle variants differ and do not replace original rights or parameters. |

**Recommended sequence.** First try the BMC011 nominal model as a
local interactive control/host handoff (not a black-box reconstruction).
In parallel, seek a fully specified native TVCA export and electrical
reference. Defer whole-device claims for digital firmware and
underdocumented physical oscillators. For comparison, use the
[three-circuit authored trial](factory-trial.md) and the
[real passive attenuator](factory-real-attenuator.md) as positive controls;
neither is a new active real-source result.

The opt-in [scout queue](exploratory-source-bench.md) adds independent DC,
measured VCO and firmware bench candidates without changing the eight-source bank.

## Swarm task cards

Assign separate worktrees and one design revision per task. A passing result
must identify the exact input and generated bytes, environment, typed signal
route, and what it did not establish. The runner writes metadata and reports
locally, not external source bytes in the repository.

1. **Provenance / native graph:** “Resolve the official revision, permissions
   and exact asset; list numbered pins, other representations and assumptions.
   Compare a separate authoritative export or report why the graph is not yet
   trustworthy. Include a wrong-pin or absent-value negative. Do not guess.”
2. **Model / reference:** “Pick an explicit stage and ports, defaults, source
   and load. Build an independent circuit deck or test oracle; compare
   DC/AC/transient and at least one held-out or mutated case. Separate ideal,
   data-sheet, fitted and measured modes.”
3. **Playable handoff:** “Use the actually downloaded source to build the
   plugin or emulator in an isolated host. Keep UI parameters bound to the
   verified model. Exercise reset, state recall, bounds, control polarity and
   bypass; document rates, channel count, host and failure modes. A plugin
   loading or a UI moving does not prove a match.”
4. **Independent end-to-end and publication review:** “Verify actual source
   and binary/report hashes, reproduce positive and negative cases on the
   proposed tree, and separate browser/native host/physical results. Do not
   ship third-party files or a release without permission.”

For a physical follow-up, preserve model assumptions and measurement
conditions separately from the engineering test. Read
[factory measurement](factory-measurement.md) before saying “1:1.”
