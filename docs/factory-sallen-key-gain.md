# Sallen–Key low-pass with explicit gain

Open [the example](../fixtures/factory/sallen-key-gain.cir) as a text circuit
in local Studio. The existing ideal feedback-network exporter handles it;
this is not the unity-follower-specific profile. IN is an ideal voltage
input, OUT is the ideal amplifier output, and 0 is return. Leave input
headroom: DC gain is 1.6 V/V (about +4.08 dB), not normalized unity.

With 10 kΩ series resistors and 10 nF capacitors, K = 1 + Rf/Rg. The ideal
transfer is K / [1 + (3−K)·R·C·s + (R·C·s)²], for a 1591.55 Hz natural
frequency and Q ≈ 0.7143 at K = 1.6. At K = 3 it is undamped; above K = 3
this ideal network is unstable.

Run `python scripts/check_sallen_key_gain.py` with the project dependencies.
It compares compiled 48 kHz Vult and the formula at 64 bilinear-mapped
AC points between 20 Hz and 20 kHz against a separately written ngspice
deck (VCVS open-loop gain 10⁹). The changed feedback resistor affects DC
gain; the changed feedback capacitor alters the response without changing
DC gain. Both diverge from the nominal reference. The verifier also
requires refusal of the undamped and unstable examples.

The example does not model finite bandwidth, slew, rails, real input or
output loading, a particular device, or inferred KiCad models.
