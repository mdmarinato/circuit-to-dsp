# External CD4049UB oscillator startup reference

The [Sandia Xyce regression deck](https://github.com/Xyce/Xyce_Regression/blob/480cd7ace5a50ca242fcfa73a3ca3a54c008ff40/Netlists/4049OSC/4049osc.cir)
and [its published numeric output](https://github.com/Xyce/Xyce_Regression/blob/480cd7ace5a50ca242fcfa73a3ca3a54c008ff40/OutputData/4049OSC/4049osc.cir.prn)
are used as external pinned references under the [upstream license](https://github.com/Xyce/Xyce_Regression/blob/480cd7ace5a50ca242fcfa73a3ca3a54c008ff40/README.md#copyright-and-license).
No upstream source, waveform file or derived oscillator is bundled here.

```sh
python scripts/check_xyce_4049_oscillator.py /path/to/local/4049-reference
```

The offline bench checks both source digests and accepts only the exact
audited deck. Its syntax adapter maps Xyce's no-operating-point transient
to ngspice UIC, sets the corresponding Gear option, and omits the Xyce
print statement in favor of numeric access to the same voltage. It does
not alter any device, model coefficient or circuit value. The Xyce table
contains a four-volt print offset at the output probe, removed before
measuring.

The [receipt](evidence/xyce-4049-cross-engine-2026-12-23.json) records about
5,076.391 Hz (Xyce) and 5,076.467 Hz (ngspice 44.2), a relative difference
of 0.00150%, with 54.49% high duty at the declared output. With an ordinary
initial operating point, the same ngspice circuit remains near 2.100 V,
with no rising crossings in the settled window. That is the startup
negative, not a different topology. We compare a complete 500 µs trace
using 2.5 V crossings after the first 100 µs, not startup waveform identity.

The original bytes were also refused by both current product conversion
routes on both local mounts. That refusal is separate from the successful
external numerical benchmark. Device-level support would need an explicit
bounded solver and documented startup semantics before advancing this
case through conversion. This result is not hardware, audio or plugin
qualification.
