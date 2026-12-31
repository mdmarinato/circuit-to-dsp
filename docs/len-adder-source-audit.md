# Len Popp Unity-Gain Mixer / Precision Adder: source audit

Original [pinned project](https://github.com/Len42/Synth/tree/df2c9bce0b41f2facde5b948054e239a5dcf9d07/modules/Adder), author Len Popp, CC BY 4.0 as declared in its README. This is a review lane, not a playable mono catalog entry, not a physical certificate, and not a substituted circuit. Source and vendor files were read locally; only derived numerical and graph facts are stored.

## Checkpoint 199

Pinned original two-sheet source: 52 components, 31 nets and 176 declared contacts; the original excluded A1 cable is explicitly pinless, not reconstructed. All observed declared contacts represented; native hierarchy closure two files. Source topology only, not device certification.

[Measured receipt](../database/source-revision-audits/len-adder-hierarchy-199.json).

## Checkpoint 200

Same-revision board contains all 176 numbered pad identities, 51 electrical reference values and four separate padless graphics. Every contact partition matches (31/31), but 10 net partitions are renamed, yielding 36 contact-label differences. Exact declared facts are **not** equal. No copper continuity certificate.

[Measured receipt](../database/source-revision-audits/len-adder-pcb-partition-200.json).
