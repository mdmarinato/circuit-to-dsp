# Level-1 MOS structural adapter gate

**Lab only.** A Level-1 DC match is not enough to admit the pinned
[Sandia CD4049UB test oscillator](xyce-4049-reference.md) to conversion.
Do not reroute arbitrary SPICE to a simulator or replace a detailed MOS
model with an ideal gate. The pinned locally audited external deck stays
a product-input refusal.

## What must survive a projection

- D/G/S/B order is semantic. The two CMOS inverters each contain a PMOS
  with bulk tied to its source on VDD, and an NMOS with bulk tied to its
  source on return. Preserve the two subcircuit pin orders and original
  terminal identities when flattening. Keep R1 and R2 separate branches
  and C1 between its original nodes, not automatically shunted to ground.
- Resolve device geometry and defaults using the exact engine version
  and include that provenance. For example, the
  [Xyce MOS device reference](https://xyce.sandia.gov/files/xyce/Xyce_Reference_Guide_7.6.pdf#page=291)
  documents 100 µm W/L defaults. Geometry affects both current
  and the scaling of overlap capacitances; W/L alone is insufficient.
- Preserve polarity and the complete card, including VTO/KP/GAMMA/PHI/LAMBDA,
  RD/RS, IS/PB/MJ, CBD/CBS and CGSO/CGDO/CGBO. Validate drain/source
  series resistance, junction diode current and depletion charge, and
  geometry-scaled gate overlap charge independently before letting the
  combined primitive pass. Use
  [the ngspice device parameter definitions](https://nmg.gitlab.io/ngspice-manual/mosfets/mosfetmodels_nmos_pmos/ngspicelevel1%2C2%2C3and6parameters.html)
  to freeze declared units and names. Do not fill missing or unsupported
  parameters with convenient alternatives. Temperature, multiplier,
  area, and other potentially implicit defaults must be audited, not
  inferred from the close result on a different engine.
- Separate startup mode from the topology: explicit zero *stored charge
  history* skips the DC solve, does not change source waveforms, and
  is not a claim that driven algebraic nodes are held at zero. In
  particular it is not a power supply ramp, random kick, or initialized
  oscillation phase. Keep timestep/method and state provenance in a
  reproduction record. A steady-state-only output cannot pass a
  startup bench.

## First achievable gate

`PYTHONPATH=tests:. python -m unittest test_mos_level1_bounds` compares an
independently authored Level-1 NMOS channel law with ngspice in cutoff,
triode and saturation at two different reverse-bias conditions (four
40-point sweeps). A wrong bulk tie or wrong W/L cannot be hidden by this
simple gate. A separate unloaded DC-driven resistor/capacitor with an
off NMOS measures the same topology with zero stored charge versus a
solved operating point. This gate is DC/initial-state evidence only; it
does not implement a MOS adapter.

Before considering the full typed projection, qualify one authored
four-terminal device for gate overlap and junction charge versus bias
and for series resistance at nonzero current, with negative W/CGDO,
RD, swapped D/B, and dropped-CBD mutations. Then qualify the inverter
switching transfer and both startup modes on the whole oscillator with
predeclared output/internal-node error tolerances and bounded solver
steps. Publish frequencies only after passing the named startup and
early-trace tests. No generated audio, physical validation, or
steady-state emulation claim is part of this gate.
