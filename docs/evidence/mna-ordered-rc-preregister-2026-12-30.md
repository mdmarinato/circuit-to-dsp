# Preregistered ordered pair passive two-capacitor study

Base: d4578298eb8ca0e4d53230e404167e3a0529c40f.

Frozen authored passive RC population: two grounded low-pass
ladders, two floating high-pass ladders (one reversed capacitor
orientation, altered resistor/capacitor values), two mixed ladders
(one input-to-middle capacitor and output-to-ground capacitor,
one reversed capacitor orientation and changed ratios). Include a
parallel-dependent capacitor control. Retain independent storage,
ordinary raw guard, and original topology limits; explicit
experimental equilibration only for the ordered candidate.

| Fixture | R1, R2 | C1, C2 | C1/C2 terminals |
| --- | --- | --- | --- |
| grounded | 10k, 20k | 47n, 68n | middle-0, out-0 |
| grounded_asym | 2.2k, 47k | 10n, 100n | middle-0, out-0 |
| floating | 10k, 20k | 47n, 68n | in-middle, middle-out |
| floating_reverse | 4.7k, 33k | 100n, 22n | middle-in, out-middle |
| mixed | 10k, 22k | 47n, 22n | in-middle, out-0 |
| mixed_reverse | 3.3k, 47k | 33n, 68n | middle-in, 0-out |

Grounded case R1 in-middle, R2 middle-out. Floating case R1
middle-ground, R2 out-ground. Mixed case R1 middle-out, R2
out-ground. Reject a redundant parallel cap oriented/magnitude
variant. For each eligible fixture measure middle/out, two
capacitor drops and VIN current (30 probes), mapped independent
ngspice impulse, all-node conservation and nonimpulse sequence
against unreduced full MNA reference. Compare the existing
single-word and ordered sources as separate numerical
experiments. Same sample counts, scalar units and absolute/
relative/tail limits. No new product scope or CLI change.
