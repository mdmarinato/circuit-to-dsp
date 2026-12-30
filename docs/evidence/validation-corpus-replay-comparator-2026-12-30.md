# Cross-checkpoint validation classifications

A replay of a fixed corpus must preserve individual membership,
expected and actual classifications, recorded input/source hashes,
stimulus and probe denominators where the report contains them,
not simply aggregate counts. The comparator provides four explicit
fixed profiles (16 series variants, 51 MNA CLI cases, 28 signed
CLI attempts, 28 two-word CLI attempts), requires a complete
passing corpus report for each side, and rejects duplicate cases,
changed classification, missing identities, changed limits/stimuli
or differing recorded source hashes. It does not compare numerical
roundoff metrics or infer unavailable identities. The existing
MNA CLI report lacks per-input hashes and the two-word CLI report
does not record per-source hashes; these limitations are explicit.

    python -m scripts.compare_validation_corpora baseline.json replay.json --profile variants
    python -m scripts.compare_validation_corpora baseline.json replay.json --profile mna-cli
    python -m scripts.compare_validation_corpora baseline.json replay.json --profile signed-cli
    python -m scripts.compare_validation_corpora baseline.json replay.json --profile two-word-cli

The checkpoint 36 baseline versus checkpoint 60 isolated
reference replay matched all 16 variant classifications and
their 16 input/15 exported source hashes; all 51 MNA CLI
member/profile classifications and recorded probe counts; and
the 28 signed CLI attempts with 28 input/24 exported source
hashes. Separate ordered active and Sallen-Key research reports
also reproduced exactly after the isolation change. This does
not modify the export default or establish authenticity.
The three focused comparator tests exercise changed case
identity, hash, outcome, count, duplicates and probe count.

    python -m unittest discover -s tests -p test_compare_validation_corpora.py -v
