# Generic ideal loaded-blend signal profile

This is an original generic signal-transfer kernel for four
independent normalized voltage inputs and two electrical blend
fractions, with two independent outputs. Fixed assumptions:
ideal amplifiers, nominal 100 kΩ input/summing and potentiometer
resistances, 220 kΩ second-feedback resistance, zero input source
resistance and 100 kΩ hypothetical output load. It does not
model rail saturation, device grade, power supply, physical pot
travel or full hardware. Inputs are finite in [-1,1] and
electrical controls finite in [0,1]; no arbitrary physical
control or device interpretation is inferred.

## Checkpoint 659

[Source](../../circuit2dsp/loaded_blend_profile.py),
[diagnostic](../../scripts/check_loaded_blend_profile_runtime.py)
and [receipt](../../database/source-revision-audits/ideal-loaded-blend-profile-659.json)
compile the generic original kernel to actual Vult JS and
C++ and compare both with independent ideal KCL from the
previously measured loaded-blend boundary. 1125 frames and
2250 scalars per host pass the 2 µV normalized voltage
bound; maximum error 1.06e-12 JS and 1.70e-7 native.
All independent basis outputs are exactly isolated, native
repeat is exact and JS repeat/partition are exactly identical.
Five invalid JS fixture controls and an invalid native control
are refused. This is a standalone diagnostic profile, not yet
a user-facing export, DAW plugin or physical qualification.
The separately measured TL074 high-frequency and null refusals
are not replaced by this ideal result.
