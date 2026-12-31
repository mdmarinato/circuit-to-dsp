# Flat SPICE conditional topology boundary

The generic importer used to keep a load resistor from a false SPICE branch
and produce the same DSP as if that resistor were unconditional. It now
refuses conditional topology before deriving the circuit graph or an export.

## Owned operating-point control

Run the following authored deck in ngspice and read `v(out)`. Then remove
only `.if (0)` and `.endif`, keeping the resistor. This is an electrical DC
comparison, not a sound or hardware test.

```spice
Owned conditional control
Vin in 0 1
R1 in out 1k
C1 out 0 10n
.if (0)
R2 out 0 1k
.endif
.op
.end
```

The native operating point is **1.0 V** with the false condition and
**0.5 V** with the resistor unconditional. ngspice also accepts the compact
form `.if(0)`; the importer reports its opening line too. This agrees with the DC
open capacitor and equal-resistor divider calculations. The Studio
control uses the same R/C network with implicit input and checks refusal
on five endpoints under each HTTP mount. Unconditional input and a
comment mentioning a directive still work. No conditional evaluator,
new DSP profile, or external circuit approval is implied.


## Attached record follow-up

The whitespace/parenthesis guard still missed valid ngspice decks when
both boundary cards used attached punctuation. With 1 kΩ series and
10 nF shunt capacitance at 1 kHz, fresh ngspice workers measured:

| Owned variant | OUT magnitude (V/V) |
| --- | ---: |
| `.if,(0)` / `.endif,` | 0.9980319045 |
| `.if"(0)` / `.endif"` | 0.9980319045 |
| `.if,(0)` / `.endif; end` | 0.9980319045 |
| False branch with `.else,` and 2 kΩ alternate load | 0.6660825697 |
| False branch with `.elseif,(1)` | 0.9980319045 |
| Wrong flat 1 kΩ load | 0.4997534424 |

The measured selected branch, not the string's apparent meaning,
defines each reference. The false branch with the alternate load agrees
with the 2 kΩ divider; flattening both loads would additionally load the
output. The decorated forms all passed flat projection before this
change, and all ten actual HTTP routes accepted the comma form.

Now the same punctuation-aware boundary detects .if/.elseif/.else/.endif
before graph projection, recognizes them outside a selected Markdown
block, and stops standalone Studio parsing and raw text intake before
discarding a branch. No conditional evaluation is attempted. Comments
and unconditional decks are preserved.

Reproduce with `python -m unittest tests.test_spice_conditional_record`
and `make studio-import-check`. The baseline failed 32 Python subtests
and the new standalone Node check. The fix passed 39 focused Python
tests and all 17 Node control-flow tests. The existing browser runner
adds two conditional upload controls; real browser validation was
unavailable here. These independent software checks do not imply
physical equivalence.
