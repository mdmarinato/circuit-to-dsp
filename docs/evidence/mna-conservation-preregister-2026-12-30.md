# Preregistered offline complex-probe conservation study

Base: 01ffa82 (complex and waveform witnesses). Freeze the twelve
previously eligible explicit CLI profile/example selections: four
RC, five RLC and three native series candidates, without adding
new input scope. The 39 previously refused selections remain outside
this conservation study. The compiled waveform/sample gates are
unchanged. No claim about internal nodes of the ordinary product.

At the existing seven bilinear-mapped angular frequencies, use
the independent recorded reference and each compiled MNA probe
set. IN and ground are the defined ideal 1 V and 0 V. Derive
oriented resistor currents from node voltage and resistance,
capacitor current from the independent branch voltage jωC·V, and
inductor current from the direct current probe. Check branch
voltage relation for each C and L and sum current at every
non-input/non-ground node.

For the ngspice reference, preregister a distinct proposed KCL
residual criterion CURRENT_ATOL + RTOL·sum(|I|), and a branch
relation ATOL + RTOL·(|Vpos|+|Vneg|+|Vbranch|). Reuse the existing
absolute and relative constants without changing any gate. The
JS and native checks use the measured reference residual plus
the corresponding propagated point-error budgets: resistor
voltage tolerances divided by R, capacitor branch-voltage
tolerance multiplied by ωC, and direct inductor-current
tolerance. The inductor-voltage relation uses both node
voltage tolerances and ωL times current tolerance.
Report every node and branch's peak residual and worst ratio to
the bound. This is consistent complex-domain graph evidence,
not a claim of new physical-device accuracy.

Negative controls flip all saved current or capacitor complex
point signs while retaining unchanged metadata; per-point
errors alone could remain unchanged. The constitutive/KCL check
must reject such contradictions. Keep this a separate offline
research audit until frozen outcomes and controls are known.

    python -m scripts.check_mna_conservation_corpus
