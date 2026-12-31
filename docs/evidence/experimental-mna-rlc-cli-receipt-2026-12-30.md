# Explicit inductive MNA receipt for the checked CLI

[Roadmap](../roadmap.md) · [Frozen inductive corpus](experimental-mna-rlc-corpus-2026-12-30.md) · [R/C receipt](experimental-mna-cli-receipt-2026-12-30.md)

Base: `aa8d942ebc268591a340b70471f189c659cd9e28`.

Following the separate five-example inductive corpus qualification,
the checked automatic CLI offers a mutually exclusive, explicit
`--mna-audit-rlc` flag. Its scope is plain fixed R/L/C text graphs
with one or two independent storage elements and at least one
inductor. `--mna-audit` continues to mean R/C only. The two options
cannot be combined with each other, WDF, finite-op-amp, attenuator
or staged conversion options. Ordinary CLI and Studio behavior
remain unchanged.

```bash
python circuit2vult/circuit2vult.py examples/series_rlc_high_pass.cir --mna-audit-rlc --out build/rlc-audited
```

After the existing export comparison has passed, the independent
cross-audit checks the exact product source, all declared internal
node and capacitor voltages, and direct oriented native ngspice
inductor-current probes. The JSON receipt explicitly identifies
profile `rlc` (or `rc` for the original flag), input, deck and Vult
source identity, seven mapped AC frequencies and separate voltage
and current units/limits. Failure or missing evidence prevents file
publication; this is an additional gate, never a replacement.

The real CLI high-pass RLC test confirms byte-identical source and
deck with ordinary conversion and a successful receipt including
the current probe. A current-only compiled-kernel mutation leaves the
product output comparison passed but prevents the actual export.
A second current-only mutation simulates a known-good bundle appearing
in the destination during the failing audit, then verifies that every
existing byte remains intact. A destination already containing that
bundle is also refused before the audit. Other tests check unsupported
profile combinations, sequential gate behavior, blocked receipt, and
staged option rejection.

```sh
python -m unittest discover -s tests -p 'test_mna_cli*py' -v
```

This verifies an opt-in bounded ideal passive CLI path. It does not
qualify a manufactured inductor, nonlinear device, source-recognition
coverage, hardware, DAW, browser, new Studio profile or release.
