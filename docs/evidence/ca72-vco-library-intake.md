# CA-72: original oscillator library intake

[Idle Foundry's CA-72](https://github.com/idlefoundry/ca-72/tree/04f58b08d8c4029564e02a8b245419433e22a618)
is an Apache-2.0 software project modelling an old-board Minimoog Model D.
This intake test uses the publisher's
[`board1-vco.lib`](https://github.com/idlefoundry/ca-72/blob/04f58b08d8c4029564e02a8b245419433e22a618/circuits/boards/board1-vco.lib)
without editing or redistributing it. The Git blob is
`b794e676f46033e6ccc53566f5a3146465bf9f58`; the SHA-256 is
`8c36e3e42788fae4059f60a79d5e10fd48cf2b6625c7e5190571bb95383c3183`.
It is a parameterized SPICE **library**, not a self-contained execution deck
or the complete instrument.

With the locked browser dependencies installed, run
`python -m scripts.check_ca72_library_intake /path/to/board1-vco.lib`
against a compatible Chromium configured for the Factory browser. It
checks the exact original payload sent on both mounts. Studio now sends
selected `.lib` files through the text intake path even when their MIME
type is generic. This gives a circuit-specific diagnostic, not support for
executing libraries. The original file returns HTTP 422 at the
`.subckt` on line 37. No DSP request follows that refusal; the previous
circuit remains active and the next owned RC file loads. No upstream library,
device model, simulation controls, plugin or media was executed.

The publisher's separate
[tracking dataset](https://github.com/idlefoundry/ca-72/blob/04f58b08d8c4029564e02a8b245419433e22a618/circuits/boards/reference/vco1-tracking.json)
contains 90 points from ngspice 47. At the published Folkman1973 trims,
R8 keys 12, 24 and 36 yield 174.638, 349.126 and 697.947 Hz respectively.
These are the publisher's simulation values, not a Circuit2DSP replay.
A [separate pulse comparison](https://github.com/idlefoundry/ca-72/blob/04f58b08d8c4029564e02a8b245419433e22a618/docs/calibration/pulse-source-20261022.md)
reports narrow duty changing from 0.179039 to 0.189008 with the real selector
network. A frequency-only check would not validate that behaviour. Do not
combine these references as one configuration. The publisher's startup
switch belongs to its bench, not to the instrument.

The next numerical step requires the exact simulator-ready bench and model
dependencies, verified independently without discarding startup,
temperature or model behaviour. Current result: intake refusal only, not a
Gate 8 positive, a conversion, or hardware validation.

## Static dependency audit

The publisher's
[bench header](https://github.com/idlefoundry/ca-72/blob/04f58b08d8c4029564e02a8b245419433e22a618/crates/ca72-lab/src/bench.rs)
names five libraries. Place their pinned originals in one directory and run
`python -m scripts.check_ca72_vco_dependencies LIBRARY_DIRECTORY`. The audit
pins every file hash, reads declarations only, and checks listed primitive
model bindings and subcircuit arity. It does not evaluate values or SPICE
commands, resolve file paths from the inputs, generate a netlist, or run the
bench. The five libraries are not redistributed.

The VCO definition contains 13 ports and 72 component/instance records,
including 14 BJTs, two JFETs and two powered 741 instances. Three explicit
CA3046 substrate contacts share the declared `sub` node. Thirteen rows are
parameterized and R20 applies the given temperature coefficient. The reference
rails use a third 741 when the separately declared reference block is
instantiated. The 741 declares two polynomial controlled sources and local
diode/BJT models; it is not equivalent to a static ideal three-pin amplifier.
The inventory also sees three other library blocks, not necessarily instantiated
in the VCO 1 bench. No declared instance in the supplied library set lacked
its named model or subcircuit arity. This does not establish dynamic behavior
or validate the generated top-level simulator deck.
