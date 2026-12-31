"""Compare two declared single-sheet KiCad contact graphs without inventing reconciliation."""
from hashlib import sha256
from circuit2vult.kicad import parse_kicad_xml, inspect_kicad_xml


def inventory(data):
    counts=inspect_kicad_xml(data)
    root=parse_kicad_xml(data)
    components={}
    pins={}
    groups={}
    declared=set()
    have_units=set()
    for component in root.findall("components/comp"):
        ref=component.get("ref")
        library=component.findall("libsource")
        values=component.findall("value")
        if len(library)!=1 or len(values)!=1:
            raise ValueError("Component lacks a unique source symbol or value.")
        components[ref]={"value":values[0].text or "","library":library[0].get("lib"),
                         "part":library[0].get("part"),"footprint":component.findtext("footprint")}
        units=component.findall("units/unit")
        if units:
            numbers=[p.get("num") for unit in units for p in unit.findall("pins/pin")]
            if not numbers or any(not n or n!=n.strip() for n in numbers):
                raise ValueError("Invalid explicit placed-unit pin inventory.")
            # Shared power pins across units can occur: contact identity is
            # the component and pin number, not the graphical unit index.
            declared.update((ref,n) for n in numbers)
            have_units.add(ref)
    for net in root.findall("nets/net"):
        contacts=[]
        for pin in net.findall("node"):
            key=(pin.get("ref"),pin.get("pin"))
            contacts.append(key)
            pins[key]={"type":pin.get("pintype"),"function":pin.get("pinfunction")}
        group=tuple(sorted(contacts))
        groups[group]=net.get("name")
    return {"sha256":sha256(data).hexdigest(),**counts,"components_by_ref":components,
            "contacts":pins,"groups":groups,"declared":declared,"have_units":have_units}


def _group(group, name):
    return {"net":name,"contacts":[list(contact) for contact in group]}


def compare_native_revisions(published, fresh):
    """Compare complete declared contact partitions and raw component facts.

    A changed label is separate from changed contact membership. Even a
    perfect declared match does not qualify a physical or projected circuit.
    """
    a,b=inventory(published),inventory(fresh)
    pa,fb=a["components_by_ref"],b["components_by_ref"]
    ref_common=pa.keys()&fb.keys()
    ca,cb=a["contacts"],b["contacts"]
    ga,gb=a["groups"],b["groups"]
    def summary(x):
        refs=set(x["components_by_ref"])
        return {k:x[k] for k in ("sha256","components","nets","pin_contacts")}|{
            "refs_without_explicit_placed_unit_pins":sorted(refs-x["have_units"]),
            "declared_unit_contacts_missing_from_nets":[list(p) for p in sorted(x["declared"]-x["contacts"].keys())]}
    changes={
        "removed_components":[{"ref":r,**pa[r]} for r in sorted(pa.keys()-fb.keys())],
        "added_components":[{"ref":r,**fb[r]} for r in sorted(fb.keys()-pa.keys())],
        "component_field_changes":[{"ref":r,"fields":{k:{"published":pa[r][k],"fresh":fb[r][k]}
                                   for k in pa[r] if pa[r][k]!=fb[r][k]}}
                                   for r in sorted(ref_common) if pa[r]!=fb[r]],
        "removed_contacts":[{"contact":list(p),**ca[p]} for p in sorted(ca.keys()-cb.keys())],
        "added_contacts":[{"contact":list(p),**cb[p]} for p in sorted(cb.keys()-ca.keys())],
        "contact_field_changes":[{"contact":list(p),"published":ca[p],"fresh":cb[p]}
                                 for p in sorted(ca.keys()&cb.keys()) if ca[p]!=cb[p]],
        "removed_net_partitions":[_group(g,ga[g]) for g in sorted(ga.keys()-gb.keys())],
        "added_net_partitions":[_group(g,gb[g]) for g in sorted(gb.keys()-ga.keys())],
        "renamed_unchanged_partitions":[{"contacts":[list(p) for p in g],"published":ga[g],"fresh":gb[g]}
                                      for g in sorted(ga.keys()&gb.keys()) if ga[g]!=gb[g]],
        "changed_declared_pins_on_common_explicit_units": [],
    }
    for ref in sorted(a["have_units"]&b["have_units"]):
        old={p[1] for p in a["declared"] if p[0]==ref}
        new={p[1] for p in b["declared"] if p[0]==ref}
        if old!=new:
            changes["changed_declared_pins_on_common_explicit_units"].append(
                {"ref":ref,"published":sorted(old),"fresh":sorted(new)})
    counts={k:len(v) for k,v in changes.items()}
    return {"schema_version":1,"scope":"declared original XML inventory and contact partition comparison only",
            "status":"different" if any(counts.values()) else "same_declared_facts",
            "source_certified":False,"physical_fidelity":"not_run","published":summary(a),"fresh":summary(b),
            "difference_counts":counts,"differences":changes}
