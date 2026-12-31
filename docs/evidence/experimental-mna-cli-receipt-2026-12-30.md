# Opt-in MNA receipt on the checked CLI export

[Roadmap](../roadmap.md) · [Cross-audit](experimental-mna-cross-audit-2026-12-30.md) · [Frozen corpus](experimental-mna-example-corpus-2026-12-30.md)

Base checkpoint: `c07ae2c16e573725554f27a1c80472872595725c`.

The existing automatic converter now exposes an **explicit optional**
`--mna-audit` gate for plain fixed R/C text decks with one or two
independent capacitor states. It does not select a different exported
kernel or change the default converter. It cannot be combined with
the WDF, finite-op-amp or attenuator model options, or run as an
experimental staged conversion.

```bash
python circuit2vult/circuit2vult.py examples/bridge_rc.cir --mna-audit --out build/rc-audited
```

The existing comparison (including any independently supplied
`--reference`) must pass first. No experimental audit can override
a failure of that comparison. The additional gate re-derives the bounded
graph from the exact same input bytes, compares its normalized deck
with the checked CLI graph, then cross-audits the exact Vult source
intended for publication. The receipt binds the input, normalized
netlist, product source and compiled-probe hashes, plus all measured
probe errors, frequencies and limits.

A failed or blocked cross-audit returns nonzero and leaves a new or
empty destination untouched; the ordinary exporter remains unchanged.
The CLI report's `hardware` remains `not_run`. This is compiled
JavaScript/independent simulator agreement over the reviewed graph,
not source-recognition, hardware, DAW or browser evidence.

Five focused tests cover real CLI export, default byte-identical source
and deck, receipt identity, unsupported/model-option and staged controls,
and both existing-gate and extra-gate failure paths. Run:

```bash
python -m unittest discover -s tests -p test_mna_cli_receipt.py -v
```
