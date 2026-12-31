# Len Popp Filter2 — pinned source review

Author's [Filter2 dual filter](https://github.com/Len42/Synth/tree/df2c9bce0b41f2facde5b948054e239a5dcf9d07/modules/Filter2)
describes two manually controlled state-variable filters, switchable
low/high/band-pass and channel-1 input normalled to channel 2. These
are author claims awaiting independent circuit review. Source CC BY 4.0;
no original native CAD/artwork redistributed.

## Checkpoint 353

Actual pinned root, PanelPower child, same-revision PCB/project and README;
all five exact Git blob SHA-1 identities match the previously registered
repository tree and pinned SHA-256. Native export two reachable sheets,
no reported diagnostic, 76 components, 56 nets and 238 unique declared
contacts all represented in literal XML inventory. Strict hierarchy
and board comparison both refuse "Missing or duplicate declared unit pins."
Six pinless components recorded separately (cable, physical hardware
or mounting holes as literally exported); 12 anonymous plated pads,
two explicitly non-plated mounting pads. No logical/physical source
completeness claim, no unrestricted imported or playable model. Do not
silently exclude missing/duplicate pins or waive original comparator refusal.

## Checkpoint 354

Actual same-revision original project DRC, KiCad 10.0.8 exit 5:
96 general warnings, 18 unconnected errors and 72 schematic parity
field warnings. Original ignored checks and 18 reported same-net
labels retained verbatim in receipt. No copper continuity certificate,
no project repair or waiver. Strict hierarchy/board comparator
refusal unchanged.

## Checkpoint 355

Separate literal unique-contact review of all 76 components and 238 contacts:
two exact TL074 state-variable channels, six pot packages (four dual-gang,
two rheostats), fixed gain/Q/frequency track contacts and original LOG labels
(not measured taper), 2.2 nF integrator capacitors, AC coupling/22 pF output
compensation, two NKK A24JP switches and original pin-3/5 bridge note,
channel-2 input J103.TN normal to IN-1, 17 mating contacts, power rails.
No repeated numbered unit declaration; six pinless components explicitly
recorded. H102/H104 each has one actual anonymous non-plated mounting
hole with no assigned net; no general importer waiver or board certification.
All seven altered contact controls refused. Actual switch connection
table still requires manufacturer and footprint review.
