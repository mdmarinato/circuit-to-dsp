# Inspect hierarchical KiCad connectivity locally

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

The [empty POLY555 export](poly555-intake.md) is still refused. The default
Studio and converter do not accept multi-sheet designs. The optional local
report includes original reference and net labels: inspect it before sharing.
