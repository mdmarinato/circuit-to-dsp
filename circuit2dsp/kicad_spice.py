"""Read a narrow, non-executable KiCad-style passive SPICE export."""

from hashlib import sha256
import math
import re

from circuit2dsp.circuit_graph import SCALE, canonical_scientific_value, parse_netlist, parse_text_netlist


TITLE = ".title KiCad schematic"
MAX_BYTES = 64 * 1024
MAX_COMPONENTS = 64
MAX_LINES = 256
REF = re.compile(r"[RCLrcl][0-9]+")
NODE = re.compile(r"/?[A-Za-z0-9_][A-Za-z0-9_/()+.\-]*")
VALUE = re.compile(r"(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:meg|[gkmunp])?", re.I)
PORTS = {"/in":"in", "in":"in", "/out":"out", "out":"out",
         "/gnd":"0", "gnd":"0", "0":"0"}


def _canonical_value(value, line):
    if VALUE.fullmatch(value):
        return value
    fixed = canonical_scientific_value(value)
    if fixed is not None:
        # Original spelling remains in the source audit.
        return fixed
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


_AC_TEST_SOURCE = re.compile(r"v[a-z0-9_]{1,31}", re.I)
_AC_PASSIVE_PREFIX = re.compile(rb"[RCLrcl][0-9]+[ \t]")
_AC_FREQUENCY = re.compile(r"([0-9]+(?:\.[0-9]*)?|\.[0-9]+)(meg|[gkmunp])?", re.I)
_AC_COUNTS = {"dec": "points_per_decade", "oct": "points_per_octave", "lin": "points"}


def is_passive_ac_test(data):
    """Select a narrow SPICE envelope; content is validated before projection."""
    if not 0 < len(data) <= MAX_BYTES:
        return False
    lines = data.removeprefix(b"\xef\xbb\xbf").splitlines()
    if len(lines) < 5 or not re.match(rb"[A-Za-z][A-Za-z-]{1,40}[ \t]", lines[0]):
        return False
    source = next((row for line in lines[1:]
                   if (row := line.strip(b" \t")) and not row.startswith(b"*")
                   and not _AC_PASSIVE_PREFIX.match(row)), b"")
    # A titled voltage source alone also describes valid synth decks. Only
    # select this parser when the input actually declares an AC analysis.
    # Passive cards may precede the test source, but another active card
    # cannot be skipped to find it.
    return (re.match(rb"[Vv][A-Za-z0-9_]{1,31}[ \t]+", source) is not None
            and any(re.match(rb"[ \t]*\.ac[ \t]+", line, re.I) for line in lines[1:]))


def _sweep_frequency(value):
    literal = canonical_scientific_value(value) or value
    match = _AC_FREQUENCY.fullmatch(literal)
    if not match or len(value) > 32:
        raise ValueError("Use bounded literal frequencies in the passive AC sweep.")
    frequency = float(match[1]) * SCALE[(match[2] or "").lower()]
    if not math.isfinite(frequency) or not 1e-6 <= frequency <= 1e9:
        raise ValueError("Use bounded literal frequencies in the passive AC sweep.")
    return frequency


def read_passive_ac_test(data):
    """Project only passive rows, not the stimulus or the SPICE commands."""
    if not is_passive_ac_test(data):
        raise ValueError("Use a titled passive SPICE AC test deck.")
    try:
        text = data.removeprefix(b"\xef\xbb\xbf").decode("ascii").replace("\r\n", "\n")
    except UnicodeDecodeError as exc:
        raise ValueError("The passive AC test format requires ASCII.") from exc
    lines = text.split("\n")
    if (len(lines) > MAX_LINES or any(len(line) > 512 for line in lines)
            or any(ord(char) < 32 and char not in "\n\t" or ord(char) == 127 for char in text)):
        raise ValueError("The passive AC test deck is too large or contains control characters.")
    end = len(lines) - 1
    while end > 1 and not lines[end].strip():
        end -= 1
    active = [index for index in range(1, end)
              if (row := lines[index].strip()) and not row.startswith("*")]
    if len(active) < 3 or lines[end].strip().lower() != ".end":
        raise ValueError("Use a passive AC sweep and a final .end.")
    sweep_index = active[-1]
    sources = [index for index in active[:-1]
               if _AC_TEST_SOURCE.fullmatch(lines[index].split()[0])]
    if len(sources) != 1:
        raise ValueError("The passive AC test requires exactly one voltage source.")
    source_index, = sources
    source = lines[source_index].split()
    tokens = tuple(token.lower() for token in source[3:])
    unit_sources = {("dc", "0", "ac", "1"), ("0", "ac", "1"), ("ac", "1")}
    if (not _AC_TEST_SOURCE.fullmatch(source[0])
            or [token.lower() for token in source[1:3]] != ["in", "0"]
            or tokens not in unit_sources):
        raise ValueError("The passive AC test requires one zero-bias unit AC source from IN to 0.")
    sweep = lines[sweep_index].lower().split()
    if (len(sweep) != 5 or sweep[0] != ".ac" or sweep[1] not in _AC_COUNTS
            or not re.fullmatch(r"[1-9][0-9]{0,2}", sweep[2])):
        raise ValueError("Use one literal .ac dec, oct, or lin sweep as the last active line before .end.")
    start, stop = map(_sweep_frequency, sweep[3:])
    if stop <= start:
        raise ValueError("The passive AC sweep must end above its start frequency.")
    title = lines[0]
    lines[0] = TITLE
    lines[source_index] = lines[sweep_index] = ""
    graph = read_kicad_style_spice("\n".join(lines).encode("ascii"))
    if graph["native_spice"]["ports"]["in"].lower() != "in" or graph["native_spice"]["ports"]["return"] != "0":
        raise ValueError("Use the same IN and 0 nodes in the passive network and test source.")
    graph["native_spice"].update(
        format="passive_spice_ac_test", source_sha256=sha256(data).hexdigest(), title=title,
        test_source={"line": source_index + 1, "reference": source[0], "role": "unit_ac_input_not_executed"},
        ac_sweep={"line": sweep_index + 1, _AC_COUNTS[sweep[1]]: int(sweep[2]),
                  "start_hz": start, "stop_hz": stop},
    )
    for component in graph["components"]:
        component["origin"]["kind"] = "passive_spice_ac_test"
    return graph


def read_uploaded_netlist(data, *, markdown=False):
    if not markdown and is_kicad_style_spice(data):
        return read_kicad_style_spice(data)
    return parse_text_netlist(data.decode("utf-8-sig"),markdown=markdown)
