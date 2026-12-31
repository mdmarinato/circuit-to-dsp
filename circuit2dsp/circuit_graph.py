"""Netlist connectivity and device identities, independent of model availability."""

from dataclasses import dataclass
from decimal import Decimal
from itertools import islice
import math
import re

from circuit2dsp.diodes import MODELS


SCALE = {"": 1, "g": 1e9, "meg": 1e6, "k": 1e3, "m": 1e-3,
         "u": 1e-6, "n": 1e-9, "p": 1e-12}
DEVICE_PINS = {
    "d": ("anode", "cathode"),
    "q": ("collector", "base", "emitter"),
    "j": ("drain", "gate", "source"),
    "m": ("drain", "gate", "source", "bulk"),
}
DESIGNATOR = re.compile(r"(vr|[rclodqjm])[a-z0-9_]+")
NODE = re.compile(r"[a-z0-9_]+")
SCIENTIFIC_VALUE = re.compile(r"(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)e[+-]?[0-9]{1,3}", re.I)
THERMAL_OPTION = re.compile(r"(?:^|[\s,])(temp|tnom)\s*=")
CONDUCTANCE_OPTION = re.compile(r"(?:^|[\s,])(gmin|rshunt)\s*=")
# ngspice recognizes CSHUNT by substring, even within a longer option
# name or attached to the directive itself. Other options use token boundaries.
CAPACITANCE_OPTION = re.compile(r"(cshunt)\s*=")
# Even bare Rseries and longer containing names enable a default series resistor.
SERIES_RESISTANCE_OPTION = re.compile(r"(rseries)")
SPICE_INLINE_COMMENT = re.compile(r"[;$]|//")
# ngspice tokenizes .end before these attached punctuation characters.
# Keep .endc and .ends distinct; neither is the end of a flat deck.
SPICE_END = re.compile(r'^\s*\.end(?:$|[\s;,()*/+\-"])', re.I)
# ngspice also accepts attached punctuation on initial-condition cards.
SPICE_INITIAL = re.compile(r'^\s*\.ic(?:$|[\s;,()*/+\-"])', re.I)
SPICE_CONDITIONAL = re.compile(r'^\s*(\.(?:if|elseif|else|endif))(?:$|[\s;,()*/+\-"])', re.I)
SPICE_HIERARCHY = re.compile(r'^\s*(\.(?:subckt|ends))(?:$|[\s;,()*/+\-"])', re.I)
SPICE_TEMPERATURE = re.compile(r'^\s*\.temp(?:$|[\s;,()*/+\-"])', re.I)


def is_spice_end_record(value):
    return SPICE_END.match(value) is not None


@dataclass(frozen=True)
class TextBlock:
    start: int
    end: int
    body_start: int
    body_end: int
    first_line: int

    def body(self, text):
        return text[self.body_start:self.body_end]


def _lines(text):
    """Yield newline-delimited lines and their original offsets in one pass."""
    start = 0
    line = 1
    while start <= len(text):
        end = text.find("\n", start)
        if end == -1:
            end = len(text)
        yield start, end, line, text[start:end]
        if end == len(text):
            return
        start = end + 1
        line += 1


def netlist_blocks(text):
    """Recognize complete .netlist/.end blocks without multiline backtracking."""
    opening = None
    for start, end, line, value in _lines(text):
        directive = value.strip().lower()
        if opening is None:
            if directive == ".netlist" and end < len(text):
                opening = start, end + 1, line + 1
        elif directive == ".end":
            block_start, body_start, first_line = opening
            yield TextBlock(block_start, end, body_start, start, first_line)
            opening = None


def _fence(value):
    """Return a same-character fence run, indented by at most three spaces."""
    indent = len(value) - len(value.lstrip(" "))
    if indent > 3 or indent == len(value):
        return None
    char = value[indent]
    if char not in "`~":
        return None
    end = indent
    while end < len(value) and value[end] == char:
        end += 1
    if end - indent < 3:
        return None
    return char, end - indent, value[end:]


def _language(tail):
    # Preserve the initial word/hyphen language identifier, ignoring attributes.
    tail = tail.lstrip(" \t")
    index = 0
    while index < len(tail) and (tail[index].isalnum() or tail[index] in "_-"):
        index += 1
    return tail[:index].lower()


def _markdown_blocks(text):
    opening = None
    languages = {"spice", "netlist", "cir", "net"}
    for start, end, line, value in _lines(text):
        fence = _fence(value)
        if fence is None:
            continue
        char, length, tail = fence
        if opening is None:
            if end < len(text):
                opening = char, length, _language(tail), start, end + 1, line + 1
        else:
            open_char, open_length, language, block_start, body_start, first_line = opening
            if char == open_char and length >= open_length and not tail.strip(" \t"):
                if language in languages:
                    yield TextBlock(block_start, end, body_start, start, first_line)
                opening = None
    if opening is not None and opening[2] in languages:
        raise ValueError("Close the Markdown netlist code block.")



def _outside_circuit_record(value):
    """Recognize circuit-like records in document prose outside a chosen block."""
    fields=value.split()
    if not fields:
        return False
    first=fields[0].lower()
    if (is_spice_end_record(value) or SPICE_INITIAL.match(value)
            or SPICE_CONDITIONAL.match(value) or SPICE_HIERARCHY.match(value)
            or SPICE_TEMPERATURE.match(value)):
        return True
    # The simulator accepts option and file-card prefixes even if an
    # argument is attached to the first token; custom model cards also
    # have punctuation boundaries. None is surrounding prose.
    if first.startswith((".opt", ".inc", ".lib")) or re.match(r"\.model\b", first):
        return True
    if re.fullmatch(r"\.[a-z][a-z0-9_]*",first) or first.startswith(".") and "(" in first:
        return True
    if first=="+":
        # A Markdown list marker alone is not a SPICE continuation.
        return len(fields)>1 and ("=" in value or re.match(r"[0-9.{+-]",fields[1]) is not None)
    match=DESIGNATOR.fullmatch(first)
    if len(fields)<3 or not all(NODE.fullmatch(v.lower()) for v in fields[1:3]):
        return False
    port=any(v.lower() in {"in","out","0","gnd"} for v in fields[1:3])
    if match:
        kind=match[1]
        if port:
            return True
        if kind in {"r","vr","c","l"} and len(fields)==4:
            literal=fields[-1]
            try:
                normalized=normalize_literal(literal,kind)
            except ValueError:
                return True
            return re.match(r"[0-9.{+\-]",normalized) is not None
        roles=DEVICE_PINS.get(kind,("out","minus","plus") if kind=="o" else ())
        return bool(roles and len(fields)==len(roles)+(1 if kind=="o" else 2)
                    and any(ch.isdigit() for ch in first))
    # Other ordinary SPICE card types are not imported here, but must not
    # disappear outside the chosen circuit (e.g. a voltage source).
    return bool(re.fullmatch(r"[viexfgbhkstwau][a-z0-9_]*[0-9][a-z0-9_]*",first)
                and (port or len(fields)>=4))


def _refuse_outside_block(text,block,*,allow_prose=False,first_line=1):
    for start,end,number,value in _lines(text):
        if not (end<=block.start or start>block.end):
            continue
        row=value.strip()
        if not row or row.startswith("*"):
            continue
        if not allow_prose and end<=block.start and row.lower().split(None,1)[0]==".title":
            continue
        if not allow_prose or _outside_circuit_record(row):
            raise ValueError(f"Unselected circuit content outside the netlist block on line {first_line+number-1}. "
                             "Use one complete circuit deck.")



def normalize_record_text(text,first_line=1):
    """Normalize documented line endings, not invisible extra record separators."""
    text=text.replace("\r\n","\n").replace("\r","\n")
    line=first_line
    for char in text:
        code=ord(char)
        if char=="\n":
            line+=1
        elif (code<32 and char!="\t") or 127<=code<=159 or code in (0x2028,0x2029):
            raise ValueError(f"Unsupported control or line separator U+{code:04X} on line {line}. "
                             "Use ordinary newline-delimited circuit records.")
    return text


def parse_text_netlist(text, *, markdown=False):
    text = normalize_record_text(text)
    if not markdown and text.startswith("$ "):
        from circuit2dsp.circuitjs import passive_lines
        text = passive_lines(text)
    if markdown:
        blocks = list(islice(_markdown_blocks(text), 2))
        if len(blocks) > 1 or (blocks and next(netlist_blocks(
            text[:blocks[0].start] + text[blocks[0].end:]
        ), None) is not None):
            raise ValueError("Use one netlist block in the Markdown file.")
        if blocks:
            _refuse_outside_block(text,blocks[0],allow_prose=True)
            return parse_netlist(blocks[0].body(text), first_line=blocks[0].first_line)
        if next(netlist_blocks(text), None) is None:
            raise ValueError("Markdown needs one spice or netlist code block, or a .netlist … .end block.")
    return parse_netlist(text,allow_surrounding_prose=markdown)


def canonical_scientific_value(literal):
    """Normalize a bounded exponent literal without accepting expressions or trailing scale."""
    if len(literal) <= 32 and SCIENTIFIC_VALUE.fullmatch(literal):
        number = Decimal(literal)
        if number > 0 and -18 <= number.adjusted() <= 12:
            fixed = format(number, "f")
            return fixed.rstrip("0").rstrip(".") if "." in fixed else fixed
    return None


def normalize_literal(literal, kind):
    """Convert engineering labels to unambiguous SPICE scale factors."""
    unit = {"r": "ohm", "vr": "ohm", "c": "f", "l": "h"}[kind]
    if kind in {"r", "vr"}:
        # Bare M retains its SPICE milli meaning. MΩ and 2M2 denote megaohms.
        literal = re.sub(r"M(?=Ω$|(?i:ohm)$|[0-9])", "meg", literal)
    literal = literal.lower().replace("ω", "ohm").replace("µ", "u").replace("μ", "u").removesuffix(unit)
    if kind in {"r", "vr"}:
        if re.fullmatch(r"[0-9]+r", literal):
            return literal[:-1]
        if re.fullmatch(r"r[0-9]+", literal):
            return "0." + literal[1:]
    embedded = re.fullmatch(r"([0-9]+)(meg|[rkmunp])([0-9]+)", literal)
    if embedded:
        suffix = embedded[2]
        if suffix == "r":
            if kind not in {"r", "vr"}:
                raise ValueError("Use R notation only for resistors.")
            suffix = ""
        return f"{embedded[1]}.{embedded[3]}{suffix}"
    return literal


def _refuse_model_file(directive, line):
    # ngspice dispatches file cards by the .inc/.lib prefix, not just
    # the canonical spelling (even suffix extensions can resolve files).
    if directive.lower().startswith((".inc", ".lib")):
        # Preserve the directive spelling without echoing an attached filename.
        spelling = re.match(r"\.[a-z]+", directive, re.I)[0].lower()
        raise ValueError(f"SPICE model file directive ({spelling}) on line {line} is unsupported. "
                         "Use a supported self-contained model or inspect the original in a SPICE simulator.")


def check_model_file_directives(data):
    """Report unresolved dependencies before choosing a typed text profile."""
    # Invalid UTF-8 still belongs to the selected parser's ordinary diagnostic.
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return
    for number, row in enumerate(text.splitlines(), 1):
        fields = row.split(None, 1)
        if fields:
            _refuse_model_file(fields[0].lower(), number)


def parse_netlist(text, *, page=None, first_line=1, vector_origins=None, allow_surrounding_prose=False):
    """Normalize connectivity, keeping PDF coordinates or text line provenance."""
    text=normalize_record_text(text,first_line)
    # Refuse unsupported state and dependencies before projection, even
    # outside a selected .netlist block. Never resolve an external file.
    options_continuation = False
    for number, row in enumerate(text.splitlines(), first_line):
        fields = row.lower().split(None, 1)
        if not fields or fields[0].startswith("*"):
            continue
        directive = fields[0]
        if not directive.startswith("+"):
            # ngspice recognizes the .opt prefix, including .option/.options.
            options_continuation = directive.startswith(".opt")
            option_text = fields[1] if len(fields) > 1 else ""
        else:
            option_text = row.lstrip()[1:].lower()
        if options_continuation:
            active_options = SPICE_INLINE_COMMENT.split(option_text, maxsplit=1)[0]
            if option := THERMAL_OPTION.search(active_options):
                raise ValueError(f"SPICE temperature option ({option[1]}) on line {number} is unsupported. "
                                 "Use a SPICE simulator to preserve the specified temperature.")
            if option := CONDUCTANCE_OPTION.search(active_options):
                raise ValueError(f"SPICE conductance option ({option[1]}) on line {number} is unsupported. "
                                 "Use a SPICE simulator to preserve the specified conductance.")
            active_card = SPICE_INLINE_COMMENT.split(row.lower(), maxsplit=1)[0]
            if option := CAPACITANCE_OPTION.search(active_card):
                raise ValueError(f"SPICE capacitance option ({option[1]}) on line {number} is unsupported. "
                                 "Use a SPICE simulator to preserve the specified capacitance.")
            if option := SERIES_RESISTANCE_OPTION.search(active_card):
                raise ValueError(f"SPICE series resistance option ({option[1]}) on line {number} is unsupported. "
                                 "Use a SPICE simulator to preserve the implicit inductor resistance.")
        if SPICE_INITIAL.match(row):
            raise ValueError(f"SPICE initial conditions (.ic) on line {number} are unsupported. "
                             "Use a SPICE simulator to preserve the initial state.")
        if conditional := SPICE_CONDITIONAL.match(row):
            raise ValueError(f"SPICE conditional topology ({conditional[1].lower()}) on line {number} is unsupported. "
                             "Resolve the intended variant in a SPICE simulator before importing.")
        if hierarchy := SPICE_HIERARCHY.match(row):
            raise ValueError(f"SPICE hierarchy ({hierarchy[1].lower()}) on line {number} is unsupported. "
                             "Use a verified flat netlist or inspect the original in a SPICE simulator.")
        _refuse_model_file(directive, number)
    opening_line=None
    for _,_,number,row in _lines(text):
        directive=row.strip().lower()
        if directive==".netlist":
            if opening_line is not None:
                raise ValueError(f"Nested .netlist block on line {first_line+number-1}. Use one complete circuit deck.")
            opening_line=first_line+number-1
        elif directive==".end":
            opening_line=None
    if opening_line is not None:
        raise ValueError(f"Unclosed .netlist block on line {opening_line}. Add a final .end.")
    model_card = any(re.match(r"\.model\b", value.lstrip(), re.I)
                     for _, _, _, value in _lines(text))
    blocks = list(islice(netlist_blocks(text), 2))
    original_text=text
    original_first_line=first_line
    if len(blocks) > 1:
        raise ValueError("Use one netlist block.")
    if blocks:
        first_line += blocks[0].first_line - 1
        text = blocks[0].body(text)
    components = []
    known = set()
    terminal_line = None
    for line_number, line in enumerate(text.splitlines(), first_line):
        raw_fields = line.split()
        fields = [field.lower() for field in raw_fields]
        if not fields or fields[0].startswith("*"):
            continue
        if terminal_line is not None:
            raise ValueError(f"Active SPICE content after .end on line {terminal_line} "
                             f"(first extra record on line {line_number}). Use one circuit deck.")
        if SPICE_TEMPERATURE.match(line):
            raise ValueError(f"SPICE operating temperature (.temp) on line {line_number} is unsupported. "
                             "Use a SPICE simulator to preserve the specified temperature.")
        if is_spice_end_record(line):
            terminal_line = line_number
        if fields[0].startswith("."):
            continue
        if not raw_fields[0].isascii():
            raise ValueError(f"Use ASCII component identifiers on line {line_number}.")
        match = DESIGNATOR.fullmatch(fields[0])
        if not match:
            raise ValueError(f"Invalid netlist component on line {line_number}.")
        name = fields[0]
        kind = match[1]
        roles = DEVICE_PINS.get(kind, ("out", "minus", "plus") if kind == "o" else ("1", "2"))
        if len(fields) != len(roles) + (1 if kind == "o" else 2):
            raise ValueError(f"Invalid netlist component on line {line_number}.")
        node_fields = fields[1:1 + len(roles)]
        if not all(node.isascii() for node in raw_fields[1:1 + len(roles)]):
            raise ValueError(f"Use ASCII node identifiers on line {line_number}.")
        if name in known or not all(NODE.fullmatch(node) for node in node_fields):
            raise ValueError(f"Duplicate component or invalid node on line {line_number}.")
        known.add(name)
        nodes = ["0" if node == "gnd" else node for node in node_fields]
        if len(nodes) == 2 and nodes[0] == nodes[1]:
            raise ValueError(f"{name.upper()} has both ends on one node.")
        literal = None
        magnitude = None
        if kind in DEVICE_PINS:
            if not raw_fields[-1].isascii():
                raise ValueError(f"Use ASCII model names on line {line_number}.")
            literal = fields[-1]
            if not re.fullmatch(r"[a-z0-9_][a-z0-9_.-]*", literal):
                raise ValueError(f"Invalid model name on line {line_number}.")
        elif kind != "o":
            raw_value = raw_fields[3]
            # Only the documented engineering unit glyphs may be non-ASCII.
            # Unicode case folding can otherwise silently change an identifier
            # or suffix (e.g. Kelvin sign -> k), and float accepts foreign digits.
            if any(not char.isascii() and char not in "Ωωµμ" for char in raw_value):
                raise ValueError(f"Use ASCII digits and a supported engineering value on line {line_number}.")
            literal = normalize_literal(raw_value, kind)
            literal = canonical_scientific_value(literal) or literal
            value = re.fullmatch(r"([0-9]+(?:\.[0-9]*)?|\.[0-9]+)(meg|[gkmunp]?)", literal)
            if value:
                magnitude = float(value[1]) * SCALE[value[2]]
            if magnitude is None or not math.isfinite(magnitude) or magnitude <= 0:
                raise ValueError("Component values must be finite and positive.")

        origin = {"kind": "pdf_text" if page is not None else "text", "line": line_number}
        if page is not None:
            origin["page"] = page
        pins = [{"role": role, "node": node}
                for role, node in zip(roles, nodes)]
        if vector_origins is not None:
            evidence = vector_origins[name]
            origin = {"kind": "pdf_vector", "page": page, "label": evidence["label"]}
            for pin, point in zip(pins, evidence["terminals"]):
                pin["point"] = point
        components.append({"id": name, "kind": kind, "pins": pins,
                           "value": magnitude, "literal": literal, "origin": origin})
    if not components:
        raise ValueError("No components found.")
    if model_card and any(p["kind"] == "d" for p in components):
        raise ValueError("Custom diode model cards are unsupported. Use explicit built-in models.")
    if blocks:
        _refuse_outside_block(original_text,blocks[0],allow_prose=allow_surrounding_prose or page is not None,
                              first_line=original_first_line)
    return {"version": 1, "components": components,
            "nodes": sorted({pin["node"] for component in components for pin in component["pins"]})}


def component_statement(component):
    fields = [component["id"], *(pin["node"] for pin in component["pins"])]
    if component["literal"] is not None:
        fields.append(component["literal"])
    return " ".join(fields)


def to_netlist(graph):
    return "\n".join([".netlist", *(component_statement(part) for part in graph["components"]), ".end"])


def missing_models(graph):
    devices = [f"{part['id'].upper()} ({part['literal']})" for part in graph["components"]
               if part["kind"] in DEVICE_PINS
               and not (part["kind"] == "d" and part["literal"] in MODELS)]
    if devices:
        return "Device behavior is unavailable for " + ", ".join(devices[:8]) + (" and others." if len(devices) > 8 else ".")
    return None
