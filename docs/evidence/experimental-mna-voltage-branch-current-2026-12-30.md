# Experimental oriented voltage-defined branch currents

[Roadmap](../roadmap.md) · [Complex-probe conservation](mna-conservation-2026-12-30.md)

Base: ebf1c9e1e4698d8664d727c37612d741e7d6352c.

The MNA model already solves independent V, dependent E and ideal
op-amp O branch currents, but the bounded state reduction only
exposed node voltages, capacitor drops and inductor currents.
Preserve the original oriented voltage branch metadata (positive,
negative, algebraic row and kind). The new explicit experimental
probe `voltage_branch` reconstructs the eliminated current from
the same storage-state solution, not by adding a state or deriving
it from the output waveform. Check branch row ordering, the
independent/controlled distinction, exact KCL column and zero
storage incidence. Reversed or forged metadata and unknown
branch names fail closed. Positive current leaves the first
terminal; for O the second terminal is virtual ground, with no
input current or finite rails.

The ngspice AC helper supports a separate explicit list of V/E
current vectors with restricted names, preserving the existing
inductor and voltage interfaces. It never accepts arbitrary
SPICE expressions. Direct current measurements are independent
of the circuit reduction. An ideal op-amp reference is the
existing 1e9 finite-gain proxy, not an exact physical amplifier.

    python -m unittest discover -s tests -p test_experimental_mna_voltage_current.py -v

The five regressions compare six finite-feedback branch currents
(VIN, Eraw, Ebuf for follower/inverting branches) to direct
complex MNA solves and independent SPICE current vectors, the
ideal Sallen-Key O output current to its oriented analytic
calculation and finite proxy, reject metadata/vector controls,
and execute the finite Ebuf branch's actual JS and native
float32 kernel. The Ebuf native waveform satisfies the existing
1e-9 A/V sample bound. Preliminary explicit impulse checks
show Eraw's native error is larger (1.59e-8 A/V follower,
7.07e-9 A/V inverting), so a broader active-current native
qualification is **not** claimed.

This is an offline probe API. No new active CLI/MNA import
profile, product waveform change, hardware or DAW claim.
