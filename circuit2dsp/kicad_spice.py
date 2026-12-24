"""Read a narrow, non-executable KiCad-style passive SPICE export."""

from decimal import Decimal
from hashlib import sha256
import re

from circuit2dsp.circuit_graph import parse_netlist, parse_text_netlist


TITLE = ".title KiCad schematic"
MAX_BYTES = 64 * 1024
MAX_COMPONENTS = 64
MAX_LINES = 256
REF = re.compile(r"[RCLrcl][0-9]+")
NODE = re.compile(r"/?[A-Za-z0-9_][A-Za-z0-9_/()+.\-]*")
VALUE = re.compile(r"(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:meg|[gkmunp])?", re.I)
SCIENTIFIC_VALUE = re.compile(r"(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)e[+-]?[0-9]{1,3}", re.I)
PORTS = {"/in":"in", "in":"in", "/out":"out", "out":"out",
         "/gnd":"0", "gnd":"0", "0":"0"}


def _canonical_value(value, line):
    if VALUE.fullmatch(value):
        return value
    if len(value) <= 32 and SCIENTIFIC_VALUE.fullmatch(value):
        number = Decimal(value)
        if number > 0 and -18 <= number.adjusted() <= 12:
            # Only fixed-point literals reach the existing graph, preserving the
            # original exponent spelling separately in the source audit.
            fixed = format(number, "f")
            return fixed.rstrip("0").rstrip(".") if "." in fixed else fixed
    raise ValueError(f"Use a literal SPICE value within the supported range on line {line}.")


def is_kicad_style_spice(data):
    # The title selects a grammar, not an asserted file origin.
    # lstrip/partition consider only ASCII whitespace and tolerate a UTF-8 BOM.
    head = data.removeprefix(b"\xef\xbb\xbf").lstrip(b" \t\r\n").partition(b"\n")[0]
    return head.rstrip(b" \t\r") == TITLE.encode("ascii")


def read_kicad_style_spice(data):
    if len(data)>MAX_BYTES or not is_kicad_style_spice(data):
        raise ValueError("Use a KiCad-style passive SPICE file up to 64 KB.")
    try:
        text=data.removeprefix(b"\xef\xbb\xbf").decode("ascii").replace("\r\n","\n")
    except UnicodeDecodeError as exc:
        raise ValueError("This passive SPICE format requires ASCII labels.") from exc
    if any(ord(char)<32 and char not in "\n\t" or ord(char)==127 for char in text):
        raise ValueError("Unsupported control character in the passive SPICE file.")
    lines=text.split("\n")
    if len(lines)>MAX_LINES or any(len(line)>512 for line in lines):
        raise ValueError("The passive SPICE file has too many or overly long lines.")
    records=[(number,line.strip()) for number,line in enumerate(lines,1) if line.strip()]
    if len(records)<3 or records[0][1]!=TITLE or records[-1][1].lower()!=".end":
        raise ValueError("Use one KiCad-style title and a final .end.")
    ports={}
    nodes={}
    original={}
    counts={}
    components=[]
    references=set()
    for number,line in records[1:-1]:
        if line.startswith("*"):
            continue
        if line.startswith((".","+")):
            raise ValueError(f"Directive or continuation on line {number} is unsupported. Use passive rows only.")
        fields=line.split()
        if not REF.fullmatch(fields[0]) or len(fields)!=4:
            raise ValueError(f"Unsupported passive part on line {number}. Use KiCad XML for other models.")
        ref,a,b,value=fields
        normalized_ref=ref.lower()
        if normalized_ref in references:
            raise ValueError(f"Duplicate component on line {number}: {ref}.")
        references.add(normalized_ref)
        canonical_value = _canonical_value(value, number)
        for name in (a,b):
            if len(name)>128 or not NODE.fullmatch(name):
                raise ValueError(f"Unsupported node name on line {number}.")
            key=name.lower()
            if key in original and original[key]!=name:
                raise ValueError(f"Case-conflicting node names on line {number}: {name}.")
            original[key]=name
            if key not in nodes:
                role=PORTS.get(key)
                if role is not None:
                    if role in ports:
                        raise ValueError(f"Ambiguous signal port on line {number}: {name}.")
                    ports[role]=name
                nodes[key]=role if role is not None else f"n{len(nodes)}"
            counts[key]=counts.get(key,0)+1
        if a==b:
            raise ValueError(f"{ref} has both ends on one node (line {number}).")
        components.append((number,ref,a,b,value,canonical_value))
        if len(components)>MAX_COMPONENTS:
            raise ValueError("This passive SPICE format supports at most 64 components.")
    if set(ports)!={"in","out","0"}:
        raise ValueError("Label the signal ports IN, OUT and GND, or use KiCad XML to choose them.")
    for key,num in counts.items():
        if key not in PORTS and num==1:
            raise ValueError(f"Open internal node: {original[key]}.")
    # Keep line offsets when validating the canonicalized circuit; only
    # typed fields from the records above can reach the generic parser.
    deck=[""]*len(lines)
    for number,ref,a,b,_,value in components:
        deck[number-1]=f"{ref} {nodes[a.lower()]} {nodes[b.lower()]} {value}"
    graph=parse_netlist("\n".join(deck))
    for part,(number,ref,a,b,value,_) in zip(graph["components"],components,strict=True):
        part["origin"]={"kind":"kicad_spice","line":number,"reference":ref,
                        "pin_nets":{"1":a,"2":b},"value_label":value}
    graph["native_spice"]={"format":"kicad_style_spice","source_sha256":sha256(data).hexdigest(),
                           "ports":{"in":ports["in"],"out":ports["out"],"return":ports["0"]}}
    return graph


def read_uploaded_netlist(data, *, markdown=False):
    if not markdown and is_kicad_style_spice(data):
        return read_kicad_style_spice(data)
    return parse_text_netlist(data.decode("utf-8-sig"),markdown=markdown)
