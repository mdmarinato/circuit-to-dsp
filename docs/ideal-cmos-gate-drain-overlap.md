# Declared moving-terminal gate/drain overlap in the authored startup fixture

The [pinned CGDO ablation](xyce-4049-cgdo-ablation.md) motivates this
separate idealized proof. The physical reference is not fed through this
solver. The same [owned two-stage circuit](ideal-two-stage-cmos-startup.md)
is extended with four explicitly declared *effective* Cgd values:
P1/N1 = 18/12 pF and P2/N2 = 16/11.1 pF. The callable assumes these are
farads between the moving drain and gate; it does not parse or infer W,
L, model scaling or Level-1 coefficients. The independent authored
ngspice deck declares its own model CGDO in F/m and drawn widths such
that the effective values agree. It adds no other terms.

With overlap, the first gate **does** draw displacement current.
The input and timing nodes are no longer interchangeable across the
115 kΩ bridge resistor. There are four unknowns: STAGE1, OUT, TIMING,
and INPUT. Overlap links are STAGE1–INPUT and OUT–STAGE1, with
diagonal-positive/off-diagonal-negative stamps. Every device's transfer
is reported as equal and opposite charges on its drain and gate.
Both drain voltages must remain in the source rails. An over-rail
voltage at an ideal timing or gate node is not a claim of physical
overvoltage tolerance. Internal series resistances, intrinsic charge
other than these linear effective capacitors, leakage, and forward
junction behavior are still omitted.

The independent literal reference uses the same 3.3 V DC source, MOS
channels, feedback resistors, ground capacitors, and floating timer.
No startup kick, ramp, clock, or stored phase is added. The immutable
operating-point case stays fixed and agrees within 4.70 nV. For the
18 µs zero-external-charge history using
0.2 ns backward Euler, maximum error across all four nodes is 1.928 mV
against ngspice. INPUT and TIMING differ by up to 2.587 V. Maximum
KCL residual is below 5e-11 A; total terminal charge closure is
8.08e-28 C and each moving-terminal pair sums to zero.

The nominal overlap deck has one OUT rise at about 14.90479 µs.
The independently authored omission variant changes only CGDO back
to zero and has two rises (3.764 and 15.7657 µs), with over 3.291 V
maximum trace difference. The typed solver with all overlap caps
explicitly set to zero also differs by over 3.290 V in the first 6 µs.
These are finite-window numerical startup trajectories, not a
steady-state frequency or hardware claim.

Nominal authored text SHA-256:
- OP: `a198eb4128d2e51c73e700dc7758d2d3654a7648137e641f58a9ca4eb06df99d`
- UIC: `bb277a6249288df663eb4ebadba8d21243e2b5f66fbff98333f844451b4092b0`

```sh
PYTHONPATH=tests:. python -m unittest test_cmos_overlap_start
```

The solver is read-only and purely numerical. There is no new product
conversion path, external deck support, playback, export or server
behavior. The exact original remains unqualified as a device-level
projection.
