# External KiCad pilot: Len Popp's passive attenuator

This qualification starts from Len Popp's
[original native schematic](https://github.com/Len42/Synth/blob/df2c9bce0b41f2facde5b948054e239a5dcf9d07/misc/Attenuator/Attenuator.kicad_sch)
at revision `df2c9bce0b41f2facde5b948054e239a5dcf9d07`. The
[author's documentation](https://github.com/Len42/Synth/blob/df2c9bce0b41f2facde5b948054e239a5dcf9d07/misc/Attenuator/README.md)
describes a bidirectional passive device and declares CC BY 4.0. The circuit
has two 10 kΩ series arms and a 1.2 kΩ return arm. The jack tips and common
sleeve define signal and return; both switched contacts are unconnected.
The external files and generated bundles are not included here.

## Reproduce locally

From the repository root, with KiCad CLI 10.0.8, project Python/Node
dependencies, libngspice, and Chromium available:

```sh
scratch=$(mktemp -d)
curl -fSL https://raw.githubusercontent.com/Len42/Synth/df2c9bce0b41f2facde5b948054e239a5dcf9d07/misc/Attenuator/Attenuator.kicad_sch \
  -o "$scratch/Attenuator.kicad_sch"
kicad-cli sch export netlist --format kicadxml \
  -o "$scratch/Attenuator.xml" "$scratch/Attenuator.kicad_sch"
python scripts/check_attenuator_browser.py --source "$scratch/Attenuator.xml" \
  --model-output "$scratch/studio"
python scripts/check_attenuator_reference.py "$scratch/studio" --case len-popp
```

The source schematic SHA-256 is
`ba19951dba0c65584dc760a07a2ba7da532219d5e3850cdfbf3ce727d180230a`.
The tested XML SHA-256 was
`96873a4462ac6b0e589ac9a3e37de5fb2b6ce7c9442c19645bb825bbf7dc7666`;
its exporter metadata can vary with date and path. The browser record binds
the actual XML and exported Vult. Chromium 151 covered both Studio mounts,
both declared jack directions and two declared loads (eight Vult exports).
The independent ngspice comparison differed by at most
`3.443e-9 dB`. Both directions gave approximately −20.313 dB at 100 kΩ and
−19.496 dB at 1 MΩ. No hand edits to the netlist were needed.

With the [pinned DPF revision](https://github.com/DISTRHO/DPF/tree/4238e1c7f0351bbe488d79f0899c540543ac7583)
checked out at `build/dpf` and the optional Pedalboard dependency installed:

```sh
python scripts/build_plugin.py "$scratch/studio/prefix-J2-1000000.vult" \
  --dpf build/dpf --output "$scratch/plugin"
g++ -std=c++17 -Ibuild/dpf plugins/check.cpp -ldl -o "$scratch/host"
"$scratch/host" "$scratch/plugin"/*.vst3/Contents/*/*.so \
  "$scratch/plugin"/*.clap "$scratch/plugin"/*-ladspa.so
python scripts/check_vst3.py "$scratch/plugin"/*.vst3
```

The tested Vult source SHA-256 was
`9987b4b77e636ecfd87d3c5edd4fb5ca88c79cd11480f950e72055388cd5c54d`.
The 48 kHz mono CLAP and VST3 outputs matched the fixed circuit's predicted
gain of 0.105969622 V/V within `1e-7` absolute per sample. The VST3 mix and
44.1 kHz bypass checks passed. The VST3 host reported DPF reference-count
warnings at teardown.

Studio requires an explicit input jack and output load. The load is an
assumption, not a component found in the schematic; the source is ideal.
This checks one topology and local native test hosts, not a general KiCad
converter, a commercial DAW session, or a physical unit.
