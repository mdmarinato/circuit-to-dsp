# Inspect hierarchical KiCad connectivity

Use the separate inspector on **populated version-E KiCad XML**. It prints
the declared topology as JSON without flattening the circuit, producing a
converter netlist, inferring electrical port roles, or generating DSP.

```sh
python -m circuit2vult.kicad_hierarchy /path/to/export.xml
```

Sheet instances retain their opaque ID paths even when the display names are
the same. Each component must resolve to exactly one declared instance.
KiCad net contacts use a global reference and a pin number; repeated
references, missing active pin declarations and unbound/duplicate contacts
are refused rather than guessed. Literal net codes remain distinct even
when names repeat. A net marked `cross_instance` has contacts in more than one
sheet instance; that does not identify whether the source used a global label,
a hierarchical port or another wiring mechanism.

A fresh KiCad 10.0.8 export of the [pinned Eddy Bergman VCO Maximus project](https://github.com/eddybergman-rgb/VCO-MAXIMUS/tree/5c6b168b16b86b67bf1f9d189a9a20048e8ccf2e)
gave **four sheets, 114 components, 89 nets, 366 contacts and 21
cross-instance nets** in the local inspector. Both default HTTP mounts still
refused conversion intake. The [aggregate receipt](evidence/eddy-maximus-topology-2026-12-23.json)
contains only counts and provenance; original assets are not redistributed.
These are reported connections, not functional, hardware or signal validation.

The [empty POLY555 export](poly555-intake.md) is still refused. The
server-backed Studio now accepts a populated, validated hierarchy for
**inspection only** and leaves the previous circuit active. An upload shows
counts but does not bind ports, flatten the circuit, or generate DSP. For
more detail, use the separate local report below. It includes original
reference and net labels: inspect it before sharing.

A stock `Mechanical:MountingHole` with an explicit empty pin declaration
and a matching pinless library definition can appear in the component
count, but no net may refer to it. This does not exempt arbitrary custom
symbols or a mounting-hole pad from the numbered-pin checks. See the
[side-by-side instrument checks](evidence/native-instrument-intake.md).

To view the same report without reading JSON in an editor, save the CLI
output to a file and open **Circuit library → Inspect KiCad report** in
Studio. The viewer reads the file locally, lists sheet instances, and links
each cross-instance net to its sheets. It can open offline with the rest
of the standalone Studio. The 2 MiB viewer limit is separate from the CLI
input limit. The viewer checks report consistency but does not authenticate
the source digest or verify that the pictured hardware follows the report.
Closing it leaves the current circuit untouched.

## Full source inventory versus a successful partial export

The pinned Eddy Maximus root declares three child schematic files. All four
files at the registered revision were retrieved, matched against their Git
blob identities and SHA-256 digests, and freshly exported. KiCad 10.0.8
reported 114 components, 89 nets and all 366 declared unit contact identities
present. This is the declared export, not a physical validation.

A controlled copy omitted only `vco_max_pinheaders.kicad_sch`. KiCad returned
exit code zero without export messages and retained four sheet declarations
and 89 nets, but produced **106 components and only 306 contacts**. All 306
remaining declared contacts were present. Thus both successful export and
100% of the exported pin declarations are insufficient to establish source
completeness. A reviewed, pinned source inventory must also be verified.

See the [observed full and omitted-source receipts](../database/source-revision-audits/eddy-maximus-181.json).
The local `verify_native_bundle(directory, expected_files)` helper checks
every explicitly reviewed file and refuses missing, changed or linked paths.
Its manifest is not a dependency parser; a reviewer must establish its
inventory from the original source hierarchy. The standalone XML inspector's
optional `--contact-coverage` flag separately lists absent declared contact
identities, without guessing whether a contact is intentionally unconnected.
Neither check qualifies DSP or authorizes flattening or model selection.

The reproducible preflight/export entry point accepts a reviewed inventory
manifest, snapshots the verified bytes into a temporary directory and runs
KiCad only after all expected files have passed. Unlisted files in the source
directory are not copied. A manifest is not an automatic hierarchy discovery
tool; the trusted source inventory and original project must be reviewed first.

```sh
python scripts/check_native_hierarchy_bundle.py --directory /path/to/source \
  --manifest database/source-revision-audits/eddy-maximus-181.json
```

The [repeat through the actual CLI](../database/source-revision-audits/eddy-maximus-182.json)
observed all 366 declared contacts again and refused the missing-child
control before launching CAD. This is still an inspection-only path.

The same preflight was applied to BleepSound's pinned CD40106 VCO native
project: four exact files, 127 components, 93 nets, all 375 declared contacts.
Each of three temporary copies omitted one distinct child. All three bare
KiCad exports returned zero; the resulting incomplete component/net/contact
counts were Power 111/86/313, WaveConverter 98/68/286, octave switch 105/72/301.
Unlike the Maximus example, they also left 22, 26, and 12 declared contacts
absent, respectively. The inventory gate rejected all three before export.
[Measured receipts](../database/source-revision-audits/bleepsound-183.json).
This verifies the source-file inventory and exported declarations only; no
CD40106 oscillator timing or physical equivalence is claimed.

Studio's live XML inspection now reports the declared pin count and the
number of those contacts absent from the uploaded XML's net rows. It always
states that original source inventory is unverified; a complete-looking XML
cannot establish whether a sibling schematic was omitted. Both HTTP mounts
were exercised with the six actual full and omitted-child Maximus/BleepSound
exports (12 requests): all counts matched the above controlled receipts,
and none returned a DSP model. Maximus's omitted-child control has zero
absent declared contacts, which reproduces why inspecting XML alone cannot
clear the inventory gate. The client refuses inconsistent counts and any
claim that this XML-only endpoint verified the original inventory.

A reviewed manifest can itself accidentally omit a referenced child. The
export entry point now independently parses modern KiCad S-expressions,
identifies placed sheet records and literal same-directory child filenames,
walks the dependency closure, and rejects missing, extra, cyclic, ambiguous
or unsupported source paths before export. Repeated sheet instances count
separately from unique files. Paths involving parent directories, dynamic
variables or nested path syntax are explicitly unsupported until their
resolution semantics are qualified. The exported sheet count must match the
number of declared instances. This is a bounded dependency inspector, not
proof of every library definition, electrical connection or device model.

Both original four-file projects were exported through the updated entry
point. All 366 and 375 contacts were reproduced, respectively. Each of six
controls removed just one child from its reviewed manifest while leaving all
original files physically available. All six refused before CAD because
the referenced dependency was absent from the verified snapshot. See the
[actual dependency checks](../database/source-revision-audits/hierarchy-dependency-185.json).
