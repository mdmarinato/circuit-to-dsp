"""Read-only bounded structural review of DipTrace schematic XML, not DSP import.

Vendor specification, revision 7276:
https://www.diptrace.com/support/tutorials/xml_specs_Schematic_html/
Part pins are positional indices, not physical pin numbers. This diagnostic
does not establish that an XML file was a pristine export of any DCH.
"""
import argparse,json,re
from hashlib import sha256
from pathlib import Path
from defusedxml import ElementTree as ET
MAX_BYTES=16*1024*1024
MAX_OBJECTS=100000
INT=re.compile(r"-?(?:0|[1-9][0-9]*)\Z")

def integer(value,what,minimum=0):
    if value is None or not INT.fullmatch(value):raise ValueError("Invalid "+what)
    n=int(value)
    if n<minimum or n>MAX_OBJECTS:raise ValueError("Out-of-bounds "+what)
    return n

def only(parent,tag):
    found=parent.findall(tag)
    if len(found)!=1:raise ValueError("Expected one "+tag)
    return found[0]

def dense(container,tag,id_get):
    found=list(container)
    if not found or len(found)>MAX_OBJECTS or any(e.tag!=tag for e in found):
        raise ValueError("Invalid "+tag+" list")
    for pos,e in enumerate(found):
        if integer(id_get(e),tag+" ID")!=pos:raise ValueError("Non-dense "+tag+" IDs")
        if e.get("Enabled","Y")!="Y":raise ValueError("Disabled or partial "+tag)
    return found

def inspect(raw):
    if not isinstance(raw,bytes)or not 0<len(raw)<=MAX_BYTES:raise ValueError("Bounded XML input required")
    root=ET.fromstring(raw,forbid_dtd=True,forbid_entities=True,forbid_external=True)
    if root.tag!="Source"or root.get("Type")!="DipTrace-Schematic"or root.get("Units")not in {"mm","inch","mil"}or not root.get("Version"):
        raise ValueError("Not declared DipTrace schematic XML")
    if any(e.get("ImpMode")is not None for e in root.iter()):raise ValueError("Partial plug-in exchange mode not accepted")
    library=only(root,"Library")
    if library.get("Type")!="DipTrace-ComponentLibrary":raise ValueError("Embedded design library missing")
    schem=only(root,"Schematic")
    sheets=dense(only(only(schem,"SheetSettings"),"Sheets"),"Sheet",lambda e:only(e,"Id").text)
    parts=dense(only(schem,"Components"),"Part",lambda e:e.get("Id"))
    nets=dense(only(schem,"Nets"),"Net",lambda e:e.get("Id"))
    declared={};explicit_nc=[];unconnected=[];part_rows=[]
    for pid,part in enumerate(parts):
        ref=(only(part,"RefDes").text or "").strip()
        sheet=integer(part.get("Sheet"),"part Sheet")
        if sheet>=len(sheets):raise ValueError("Unknown part sheet")
        cp=integer(part.get("ComponentPart"),"component section")
        update=integer(part.get("UpdateId"),"update ID",minimum=-1)
        pins=list(only(part,"Pins"))
        if len(pins)>MAX_OBJECTS or any(p.tag!="Pin"for p in pins):raise ValueError("Invalid part pin list")
        part_rows.append({"part_id":pid,"refdes":ref,"component_style":part.get("ComponentStyle"),"component_section_index":cp,
                          "update_id":update,"sheet_id":sheet,"pin_count":len(pins),"block_id":part.get("BlockId")})
        for i,pin in enumerate(pins):
            net=integer(pin.get("NetId"),"part pin NetId",minimum=-1)
            nc=pin.get("NotConnected","N")
            if nc not in {"Y","N"} or (nc=="Y"and net>=0):raise ValueError("Inconsistent explicit NC")
            if net>=len(nets):raise ValueError("Unknown declared pin net")
            k=(pid,i)
            if net>=0:declared[k]=net
            elif nc=="Y":explicit_nc.append(k)
            else:unconnected.append(k)
    memberships={};net_rows=[]
    for nid,net in enumerate(nets):
        name=only(net,"Name").text or ""
        pins=list(only(net,"Pins"));members=[]
        if len(pins)>MAX_OBJECTS or any(p.tag!="Item"for p in pins):raise ValueError("Invalid net membership list")
        for item in pins:
            key=(integer(item.get("Part"),"member part"),integer(item.get("Pin"),"member pin index"))
            if key[0]>=len(parts) or key[1]>=part_rows[key[0]]["pin_count"]:raise ValueError("Unknown member part/pin index")
            if key in memberships:raise ValueError("Duplicate or multi-net pin membership")
            memberships[key]=nid;members.append(key)
        net_rows.append({"net_id":nid,"name":name,"members_by_positional_index":members,
                         "wire_count":len(net.findall("Wires/Wire"))})
    if memberships!=declared:raise ValueError("Part and net pin memberships do not agree")
    return {"scope":"structural_redundant_membership_review_only","xml_sha256":sha256(raw).hexdigest(),"declared_version":root.get("Version"),
            "sheet_count":len(sheets),"part_count":len(parts),"net_count":len(nets),"parts":part_rows,"nets":net_rows,
            "connected_positional_pin_count":len(declared),"explicit_NC_positional_pins":explicit_nc,"unmarked_unconnected_positional_pins":unconnected,
            "source_DCH_provenance_qualified":False,"physical_numbered_pin_mapping_qualified":False,
            "native_hierarchy_expansion_and_copper_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("xml",type=Path);a=p.parse_args()
    if a.xml.is_symlink() or not a.xml.is_file()or a.xml.stat().st_size>MAX_BYTES:p.error("Require a bounded regular XML file")
    print(json.dumps(inspect(a.xml.read_bytes()),sort_keys=True,separators=(",",":"),allow_nan=False))
