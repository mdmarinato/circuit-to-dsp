# Len Popp Dual Mixer source audit

## Checkpoint 256

Original [Len Popp Dual Mixer](https://github.com/Len42/Synth/tree/df2c9bce0b41f2facde5b948054e239a5dcf9d07/modules/Mixer2), author CC BY 4.0, two literal reachable sheet files, same-revision PCB/project/README. Actual KiCad export without diagnostic; unique literal contact inventory 82 components, 44 nets, 226/226 declared unique contacts. Both strict schematic and board classifiers refuse missing or duplicate declared unit pins. Eleven explicit pinless components: excluded cable, six screw/standoff hardware items and four custom non-connected mounting holes. Review each by exact library, declaration, and board/BOM exclusion rather than allowing arbitrary pinless symbols.

Original board has 20 anonymous pads: 16 unassigned plated pot pads and four nonplated mounting holes. Original DRC exit 5: 89 general warnings, 18 unconnected errors, 114 parity warnings (4 extra footprints, 67 fields, 43 net conflicts). No original source modified, no source or physical certification.

- [Literal source intake and strict refusal](../database/source-revision-audits/len-mixer2-intake-256.json)
- [Original DRC receipt](../database/source-revision-audits/len-mixer2-drc-256.json)
