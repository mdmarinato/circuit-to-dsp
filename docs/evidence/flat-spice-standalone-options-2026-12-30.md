# Standalone Studio circuit-affecting option guards

The hosted flat importer already rejects unsupported temperature,
conductance, capacitance and series-resistance options. The electrical
differences were measured in the independent
[temperature](flat-spice-temperature.md),
[conductance](flat-spice-conductance.md),
[capacitance](flat-spice-capacitance-2026-12-30.md) and
[series resistance](flat-spice-series-resistance-2026-12-30.md) studies.
The standalone page, however, skipped directive rows in its editor
parser. That could silently replace a temperature, shunt or inductor
series resistance with its nominal approximation.

The production Node regression demonstrates the missing refusal before
circuit reset. The standalone guard now mirrors the existing hosted
option-card rules, including .opt prefixes, original lines, continuations,
inline and full-line comments, substring CSHUNT assignments and bare
Rseries. Both the editor and raw Markdown intake use the same guard.
No options are simulated or new profiles admitted.

Eight adverse authored controls and seven benign/comment controls
execute against the production JavaScript functions in Node; the
new regression fails before the change and all 20 Studio control-flow
tests pass afterward. Existing hosted tests remain independent.
The browser runner adds two option upload controls, but interactive
browser validation is unavailable in this environment. The prior
numerical evidence is retained rather than replacing it with a
browser or physical-equivalence claim.
