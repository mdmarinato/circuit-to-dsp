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

## Enhanced input/source identity reports

MNA CLI and two-word CLI corpus producers originally omitted,
respectively, all input and exported source identities, and
exported source identities alone. The underlying bundle verifiers
already independently read and hash the input/artifact bytes.
The enhanced producer records those verified source hashes and
receipt integrity in each published row, with SHA-256 input
identity on every attempted row, including refusals. The new
marker is `identity_schema: "input-source-v2"`.

For the MNA population this means 51 input identities and
12 published source identities; for the two-word population,
28 input identities and 13 published source identities. Refused
rows do not claim output hashes. The comparator requires all
these hashes in enhanced reports, rejects malformed hashes
and wrong frozen outcome counts (15/1, 12/39, 24/4, 13/15),
and does not mistake the verified artifact identity for
authenticity or a new numerical measurement.

Two enhanced reports compare all their identities. For a
historical-vs-enhanced comparison, explicitly allow the
legacy subset and inspect the actual matched hash counts:

    python -m scripts.compare_validation_corpora legacy.json enhanced.json --profile mna-cli --allow-legacy-upgrade
    python -m scripts.compare_validation_corpora legacy.json enhanced.json --profile two-word-cli --allow-legacy-upgrade

The default refuses a schema mismatch. In the explicit mixed
comparison, MNA has zero common input/source hashes and the
two-word corpus has 28 common input hashes but zero common
exported source hashes. The output labels the mixed schema
comparison; it never fills in missing historical identities.
Legacy-vs-legacy comparison remains available at its recorded
coverage. Complete historical reports from checkpoints 36 and
60 continue to compare under all four profiles.

The producer regression runs ten actual CLI attempts, one
publication and refusal for each of the three MNA profiles and
both forms for two high-Q cases. Five publications and five
refusals passed; all ten input hashes matched the attempted
bytes and all five published source identities were verified.
The historical full-population comparison and enhanced
schema mutation tests also passed.

    PYTHONPATH=tests:. python -m unittest test_compare_validation_corpora test_mna_cli_input_boundary test_corpus_identity_producers -v

## Enhanced cross-checkpoint replay

The exact checkpoint 70 commit
`218add041a50bf239c7cfb02c64eb797dbe922a1` and checkpoint 72
`0b06a9108951478ea7c05f1b8e1b303f42d51b9d` were each
replayed through the real CLI, separately, using the enhanced
producer. The comparator confirmed:

| Corpus | Attempts | Published / refused | Input hashes matched | Verified source hashes matched |
| --- | ---: | ---: | ---: | ---: |
| MNA CLI | 51 | 12 / 39 | 51 | 12 |
| Two-word CLI | 28 | 13 / 15 | 28 | 13 |

All 79 attempted input identities and 25 published source identities
matched, with no legacy schema comparison or classification drift.
The MNA probe denominators were identical. Each producer verified
its own actual delivered artifacts. The historical checkpoint 36
versus checkpoint 69 replay separately matched the four original
fixed populations at the coverage of their original schemas.
These are reproducibility and artifact identity checks, not
authentication of an outside receipt or physical measurements.
