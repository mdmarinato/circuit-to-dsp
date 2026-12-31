"""Review literal, same-directory KiCad schematic dependencies before CAD export.

This intentionally handles only modern native files and literal child names.
It does not reconstruct circuit wiring, resolve libraries, or certify hardware.
"""
import json
from pathlib import PurePosixPath
import re

_TOKEN = re.compile(r'\s+|[()]|"(?:\\.|[^"\\])*"|[^\s()"]+')
_CHILD = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_. -]*\.kicad_sch")
_MAX_BYTES = 10 * 1024**2
_MAX_TOKENS = 1_000_000
_MAX_DEPTH = 128
_MAX_INSTANCES = 256


def _parse_native(data, kind="kicad_sch"):
    if not 0 < len(data) <= _MAX_BYTES:
        raise ValueError("Native schematic size is outside the supported inspection bound.")
    try:
        source = data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError("Native schematic is not UTF-8.") from exc
    stack, root, pos, count = [], None, 0, 0
    while pos < len(source):
        match = _TOKEN.match(source, pos)
        if match is None:
            raise ValueError("Malformed native schematic token.")
        token = match.group()
        pos = match.end()
        if token.isspace():
            continue
        count += 1
        if count > _MAX_TOKENS:
            raise ValueError("Native schematic token limit exceeded.")
        if token == "(":
            if len(stack) >= _MAX_DEPTH:
                raise ValueError("Native schematic nesting limit exceeded.")
            expr = []
            if stack:
                stack[-1].append(expr)
            elif root is not None:
                raise ValueError("Multiple native schematic roots.")
            else:
                root = expr
            stack.append(expr)
        elif token == ")":
            if not stack:
                raise ValueError("Unbalanced native schematic.")
            stack.pop()
        else:
            if not stack:
                raise ValueError("Text outside native schematic root.")
            stack[-1].append(token)
    if stack or not root or root[0] != kind:
        raise ValueError(f"Expected one complete modern KiCad {kind} document.")
    return root


def _literal(token):
    if not isinstance(token, str) or not token.startswith('"'):
        raise ValueError("Expected a quoted sheet file property.")
    try:
        return json.loads(token)
    except ValueError as exc:
        raise ValueError("Unsupported escaped sheet file property.") from exc


def direct_child_files(data):
    """Read only direct placed sheet records, never strings or embedded symbols."""
    children = []
    for node in _parse_native(data)[1:]:
        if not isinstance(node, list) or not node or node[0] != "sheet":
            continue
        names = []
        for prop in node[1:]:
            if not isinstance(prop, list) or len(prop) < 2 or prop[0] != "property":
                continue
            key = _literal(prop[1])
            if key.casefold() not in ("sheetfile", "sheet file"):
                continue
            if len(prop) < 3:
                raise ValueError("Missing child sheet filename.")
            name = _literal(prop[2])
            if not _CHILD.fullmatch(name):
                raise ValueError("Unsupported child sheet path; use a literal same-directory schematic filename.")
            names.append(name)
        if len(names) != 1:
            raise ValueError("Each placed sheet must declare exactly one child filename.")
        children.extend(names)
    return children


def verify_hierarchy_dependencies(sources, top):
    """Compare the reviewed snapshot with the literal dependency closure."""
    if top not in sources:
        raise ValueError("Root schematic is not in reviewed inventory.")
    if len({name.casefold() for name in sources}) != len(sources):
        raise ValueError("Ambiguous case-folded source inventory.")
    parents = {}
    active = set()
    reached = set()
    count = 0

    def visit(name):
        nonlocal count
        if name in active:
            raise ValueError("Cyclic native sheet dependency.")
        if name not in sources:
            raise ValueError(f"Referenced child missing from reviewed inventory: {name}")
        count += 1
        if count > _MAX_INSTANCES:
            raise ValueError("Native sheet instance limit exceeded.")
        active.add(name)
        reached.add(name)
        if name not in parents:
            parents[name] = [
                (PurePosixPath(name).parent / child).as_posix()
                for child in direct_child_files(sources[name])
            ]
        for child in parents[name]:
            visit(child)
        active.remove(name)

    visit(top)
    if reached != set(sources):
        raise ValueError("Reviewed inventory contains unreachable schematic files.")
    return {"scope": "literal_native_sheet_dependencies_only",
            "reachable_file_count": len(reached), "declared_sheet_instances": count,
            "source_certified": False}
