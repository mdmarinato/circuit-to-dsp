# External sawtooth VCO: revision 1.1 intake boundary

This is an inspection-only holdout candidate. It is not a successful
synthesizer conversion or an independent hardware validation.

## Source

- [xdylanm/vco-1, pinned revision](https://github.com/xdylanm/vco-1/tree/20a4a35fc8c7e1b675316633a122c1617ed29869).
  The project credits Moritz Klein for the oscillator design. The snapshot's
  [license](https://github.com/xdylanm/vco-1/blob/20a4a35fc8c7e1b675316633a122c1617ed29869/LICENSE)
  is CC BY-SA 4.0. No upstream schematic, PDF or sim model is redistributed here.
- Native source: `hardware/vco1/vco1.kicad_sch`, Git blob
  `151e10fe6576a84794ce235691ec753de38f7c19`. The runner checks the exact
  source bytes before invoking KiCad.
- The [companion PDF](https://github.com/xdylanm/vco-1/blob/20a4a35fc8c7e1b675316633a122c1617ed29869/docs/vco1_schematic.pdf)
  labels revision 1.1 and 2024-07-26, as does the exported XML. This
  establishes a document revision match, not an as-built board match.

## Observed

KiCad 10.0.8 extracted 83 components, 60 nets and 222 contacts from the
untouched schematic. Twelve contacts around C1, D1, Q1, Q2 and U1 agree
with the documented oscillator-core signal path, including diode polarity
and the separate positive supply and return at U1. The contact check is not
a full connectivity cross-check or a device-behavior simulation.

Both Studio mounts returned inspectable topology, but no DSP. The first
projection blocker is C8 (`Device:C_Polarized_US`, 47 µF). That is a
diagnostic ordering result, not a diagnosis of the circuit. Replacing or
ignoring C8 would not establish the CD40106, transistor, op-amp or trimmer
behavior. The pinned tree contains no committed runnable SPICE deck
or tabulated period/voltage capture set.

The author's reported 2.8 V hysteresis at 12 V is useful for planning an
independent test, but is not a calibrated limit or an as-built match for
revision 1.1. The README also describes a design target of an octave per
volt, not a measured transfer dataset. The next sound comparison would
require a revision-matched runnable model and raw measurements of
thresholds, period versus CV and output levels at declared loading and
trim settings. Do not fit against those holdouts.

## Repeat the intake

In a local clone of the source project, write the exact Git blob (no
schematic edits), then run the repository's numerical inspection script:

```sh
git -C /path/to/vco-1 show 20a4a35fc8c7e1b675316633a122c1617ed29869:hardware/vco1/vco1.kicad_sch > /tmp/vco1-pinned.kicad_sch
python -m scripts.check_external_vco1_intake /tmp/vco1-pinned.kicad_sch
```

The generated XML contains volatile export metadata. The pinned
schematic digest and the core contact digest, not the XML file digest,
are the reproducible identities. The runner does not simulate the native
design or call the DSP projection.
