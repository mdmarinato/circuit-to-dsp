# Native/published source revision comparison (2026-12-31)

The source registry already includes two Bent Wavefield KiCad circuits. Their
published XML and newly exported native schematics are **not interchangeable**.
The original files were retrieved at pinned commit
`d500381fbee2cdaac9698c79c65a488d2021faf1`, verified against the registered Git
blob identities, hashed and exported with KiCad 10.0.8. The two receipts hold
only observed inventory/contact differences, not copied schematic/XML assets.

| Source | Published components/nets/contacts | Fresh components/nets/contacts | Removed/added contact partitions |
| --- | --- | --- | --- |
| APC | 8/9/28 | 13/14/41 | 3/8 |
| Baby8 | 49/42/118 | 48/42/116 | 2/2 |

APC has five added components (C3, R2, RV1, U3, VR2), C1 value .01uf versus
.1uf, VR1 470K versus 500K, and changed connector fields. The fresh export
warns about annotation and has 11 declared U3 pin contacts absent from nets.
Baby8 loses J1 GATE, changes J2 CV to OUTPUT, and changes nine VR entries from
470K to 500K. Pin metadata differences may reflect export format/version;
a net label change without contact membership change is separately counted.
No missing contact is inferred, no version is declared authoritative, and no
physical or DSP fidelity was measured. Both remain blocked pending revision
resolution. No source reuse license has been established.

Reproduce with the exact two local original files and the SHA-256 identities in
the corresponding receipt:

```sh
python scripts/check_native_revision_pair.py --native original.kicad_sch \
  --published original.xml --native-sha256 <native_hash> \
  --published-sha256 <published_hash>
```

Fresh XML may include timestamp/path metadata, so its raw digest documents a
particular export rather than a guaranteed reproducible output. The comparator
checks declared fields and exact contact partitions, not rendered drawings or
behavior. Even identical declared facts are not a source-completeness certificate.
