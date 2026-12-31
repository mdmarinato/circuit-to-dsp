"""Compare declared schematic XML contacts with KiCad PCB pad net assignments.

Pad metadata is not copper trace continuity, electrical-rule clearance or
physical hardware validation. No missing board connections are inferred.
"""
from hashlib import sha256
from collections import defaultdict

from circuit2dsp.native_hierarchy_source import _parse_native, _literal
from circuit2vult.kicad import parse_kicad_xml, inspect_kicad_xml, KiCadHierarchyRequired
from circuit2vult.kicad_hierarchy import inspect_hierarchy, inspect_pinned_reviewed_hierarchy


def _children(node, key):
    return [x for x in node if isinstance(x,list) and x and x[0]==key]


def _field(footprint, key):
    values=[]
    for x in _children(footprint,"fp_text"):
        if len(x)>2 and x[1]==key.lower():
            values.append(_literal(x[2]))
    for x in _children(footprint,"property"):
        if len(x)>2 and _literal(x[1])==key:
            values.append(_literal(x[2]))
    if not values or len(set(values))!=1 or not values[0]:
        raise ValueError(f"Missing or conflicting board footprint {key}.")
    return values[0]


def pcb_inventory(data):
    root=_parse_native(data,"kicad_pcb")
    nets={}
    for row in _children(root,"net"):
        if len(row)!=3 or not isinstance(row[1],str) or not row[1].isascii() or not row[1].isdigit():
            raise ValueError("Unsupported board net declaration; expected numeric code and quoted name.")
        code=int(row[1]);name=_literal(row[2])
        if code in nets or name in nets.values() or (code==0)!=(name==""):
            raise ValueError("Duplicated or inconsistent board net declaration.")
        nets[code]=name
    if not nets:
        raise ValueError("Board net declarations are missing.")
    footprints={}; aliases=set(); contacts={}; graphics=[]; duplicate_pads=0; anonymous=0
    for fp in _children(root,"footprint"):
        ref=_field(fp,"Reference"); value=_field(fp,"Value")
        if ref.casefold() in aliases:
            raise ValueError("Repeated board footprint reference.")
        aliases.add(ref.casefold())
        footprints[ref]=value
        pads=_children(fp,"pad")
        if not pads:
            graphics.append(ref)
        for pad in pads:
            if len(pad)<3:
                raise ValueError("Malformed board pad.")
            pin=_literal(pad[1]); rows=_children(pad,"net")
            if len(rows)>1:
                raise ValueError("Multiple net assignments on a board pad.")
            name=None
            if rows:
                row=rows[0]
                if len(row)!=3 or not isinstance(row[1],str) or not row[1].isascii() or not row[1].isdigit():
                    raise ValueError("Unsupported board pad net assignment.")
                code=int(row[1])
                if code not in nets or nets[code]!=_literal(row[2]):
                    raise ValueError("Board pad net code/name disagreement.")
                name=nets[code] or None
            if not pin:
                if name is not None or pad[2]!="np_thru_hole":
                    raise ValueError("Anonymous electrical board pad.")
                anonymous+=1
                continue
            key=(ref,pin)
            if key in contacts:
                if contacts[key]!=name:
                    raise ValueError("Conflicting duplicate board pad net assignment.")
                duplicate_pads+=1
            contacts[key]=name
    if not contacts:
        raise ValueError("Board has no numbered pads.")
    return {"sha256":sha256(data).hexdigest(),"footprints":footprints,"contacts":contacts,
            "padless_footprints":graphics,"same_net_duplicate_pads":duplicate_pads,
            "anonymous_mechanical_pads":anonymous}


def compare_schematic_pcb(xml, pcb):
    try:
        s=inspect_kicad_xml(xml)
    except KiCadHierarchyRequired:
        topology=inspect_hierarchy(xml)
        s={"components":topology["components"],"nets":topology["net_count"],
           "pin_contacts":topology["pin_contacts"]}
    return _compare_validated_schematic_pcb(xml, pcb, s)


_PINNED_REVIEWED_BOARD_SHA256 = {
    "Switches":"719cd065ff49e7f107bd2eb5a228b65ba0fe109c529f828552d5c1807dca227e",
    "Filter2":"a775265940bd0e2a0083b8d8ea1b74e9a511da3339dbc87fb060139a6a501cf7",
}


def compare_pinned_reviewed_schematic_pcb(xml, pcb):
    """Exact opt-in declared pad diagnostic, no copper/certification waiver."""
    topology, coverage = inspect_pinned_reviewed_hierarchy(xml)
    name = coverage["reviewed_source"]
    if sha256(pcb).hexdigest() != _PINNED_REVIEWED_BOARD_SHA256[name]:
        raise ValueError("Not the exact pinned reviewed board.")
    s={"components":topology["components"],"nets":topology["net_count"],"pin_contacts":topology["pin_contacts"]}
    result = _compare_validated_schematic_pcb(xml, pcb, s)
    result.update(scope="exact_pinned_reviewed_schematic_xml_vs_board_declared_pad_nets_only",
                  reviewed_source=name, normalized_export_sha256=coverage["normalized_export_sha256"],
                  default_gate_unchanged=True)
    return result


def _compare_validated_schematic_pcb(xml, pcb, s):
    b=pcb_inventory(pcb); root=parse_kicad_xml(xml)
    parts={c.get("ref"):c for c in root.findall("components/comp")}
    source_contacts={(pin.get("ref"),pin.get("pin")):net.get("name")
                     for net in root.findall("nets/net") for pin in net.findall("node")}
    target=b["contacts"]; source_refs=set(parts); board_refs=set(b["footprints"])
    excluded={ref for ref,c in parts.items()
              if any(p.get("name")=="exclude_from_board" for p in c.findall("property"))}
    declared=set(); have_units=set(); values={}
    for ref,part in parts.items():
        value=part.findall("value")
        if len(value)!=1 or value[0].text is None:
            raise ValueError("Missing or ambiguous schematic component value.")
        values[ref]=value[0].text
        numbers=[p.get("num") for p in part.findall("units/unit/pins/pin")]
        if any(not number or number!=number.strip() for number in numbers):
            raise ValueError("Invalid explicit unit pin identity.")
        if numbers:
            declared.update((ref,number) for number in numbers)
            have_units.add(ref)
    board_electrical={ref for ref,_ in target}
    differences={
        "schematic_contacts_without_pads":[list(x) for x in sorted(source_contacts.keys()-target.keys())],
        "board_pads_without_schematic_contacts":[list(x) for x in sorted(target.keys()-source_contacts.keys())],
        "changed_net_labels":[{"contact":list(x),"schematic":source_contacts[x],"board":target[x]}
                              for x in sorted(source_contacts.keys()&target.keys()) if source_contacts[x]!=target[x]],
        "value_changes":[{"ref":r,"schematic":values[r],"board":b["footprints"][r]}
                         for r in sorted(source_refs&board_electrical) if values[r]!=b["footprints"][r]],
        "unexplained_schematic_refs_without_board_pads":sorted(source_refs-board_electrical-excluded),
        "declared_schematic_pin_contacts_missing_from_xml":[list(x) for x in sorted(declared-source_contacts.keys())],
        "unexplained_refs_without_explicit_units":sorted(source_refs-have_units-excluded),
        "excluded_refs_with_board_pads":sorted(excluded&board_electrical),
        "schematic_contacts_without_explicit_unit_declarations":[list(x) for x in sorted(source_contacts.keys()-declared)],
    }
    def partitions(contacts):
        groups=defaultdict(set)
        for key,name in contacts.items():
            if name is not None:groups[name].add(key)
        return {tuple(sorted(pins)):name for name,pins in groups.items()}
    sg,bg=partitions(source_contacts),partitions(target)
    partition_differences={
        "missing_schematic_partitions":[{"net":sg[k],"contacts":[list(x) for x in k]} for k in sorted(sg.keys()-bg.keys())],
        "additional_board_partitions":[{"net":bg[k],"contacts":[list(x) for x in k]} for k in sorted(bg.keys()-sg.keys())],
        "unassigned_board_pads":[list(k) for k,v in sorted(target.items()) if v is None],
        "renamed_unchanged_partitions":[{"schematic":sg[k],"board":bg[k],"contacts":[list(x) for x in k]}
                                        for k in sorted(sg.keys()&bg.keys()) if sg[k]!=bg[k]],
    }
    same_partition=(source_contacts.keys()==target.keys()
                    and not any(partition_differences[k] for k in
                        ("missing_schematic_partitions","additional_board_partitions","unassigned_board_pads")))
    return {"scope":"schematic_xml_vs_board_declared_pad_nets_only",
            "schematic_sha256":sha256(xml).hexdigest(),"pcb_sha256":b["sha256"],
            "schematic_components":s["components"],"schematic_nets":s["nets"],
            "schematic_contacts":len(source_contacts),"pcb_numbered_pad_identities":len(target),
            "pcb_electrical_refs":len(board_electrical),"pcb_footprints":len(board_refs),
            "explicitly_excluded_schematic_refs":sorted(excluded),
            "padless_board_footprints":sorted(b["padless_footprints"]),
            "same_net_duplicate_pads":b["same_net_duplicate_pads"],
            "anonymous_mechanical_pads":b["anonymous_mechanical_pads"],
            "declared_facts_match":not any(differences.values()),"differences":differences,
            "connectivity_partition_match":same_partition,"partition_differences":partition_differences,
            "source_certified":False,"physical_fidelity":"not_run","copper_continuity_verified":False}
