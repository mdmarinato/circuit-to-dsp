"""Exact original *authored ideal text* circuit definitions, not physical CAD."""

from hashlib import sha256
from pathlib import Path

from circuit2dsp.circuit_graph import parse_text_netlist

PROFILE = "owned-ideal-text-v1"
# Independently transcribed component values in base units and ordered
# terminals from the already tracked authored original source decks.
# Do not infer any external device or missing hardware from these examples.
OWNED_TEXT = {
    "diode-bridge-arm": (
        "examples/diode_bridge_arm.cir",
        "47cd2fa22d75ecadf7090532e5503311a3350fef8622a6a744fa8e92f4c28850",
        "R1 in a 2200\nR2 a out 10000\nR3 out 0 4700\nD1 a out DSCHOTTKY"),
    "rc-ladder": (
        "examples/loaded_rc.cir",
        "b2c2445627530738fab24c0cde806a65d65b01825e0fc8beced92686a0ec8482",
        "R1 in stage 10000\nR2 stage out 15000\nC1 stage 0 0.0000001\n"
        "C2 out 0 0.000000047\nRLOAD out 0 22000"),
    "rlc-band-pass": (
        "examples/series_rlc_band_pass.cir",
        "53a01267aa03a717e28448e186ba34f9178f8dae251109d861b086ff7716d5fb",
        "L1 in a 0.1\nC1 a out 0.0000001\nR1 out 0 300"),
    "rlc-high-pass": (
        "examples/series_rlc_high_pass.cir",
        "6316d61a057b70abfe670c198b866dc5cc2f1553284ec5f0d802dbc8322ec4b6",
        "R1 in a 300\nC1 a out 0.0000001\nL1 out 0 0.1"),
    "variable-rc": (
        "examples/variable_rc.cir",
        "360e4796bbb814a6e8c5acf7468f5407d088c1636d1a9e31c9d052ad9353bdf7",
        "VR1 in a 22000\nC1 a 0 0.00000001\nR2 a out 10000\nC2 out 0 0.0000000047"),
}


def verify_owned_text(id, data):
    """Require pinned original bytes and every independently reviewed terminal."""
    from circuit2vult.automatic import compare_graphs
    _, digest, expected = OWNED_TEXT[id]
    if sha256(data).hexdigest() != digest:
        raise ValueError("Authored original text source identity changed.")
    graph = parse_text_netlist(data.decode("utf-8"))
    compare_graphs(graph, parse_text_netlist(expected))
    return graph


def verify_owned_text_record(record, root):
    from circuit2vult.automatic import compare_graphs
    id = record.get("id")
    if id not in OWNED_TEXT:
        raise ValueError("Unrecognized authored text source.")
    path,digest,_=OWNED_TEXT[id]
    if record.get("source_asset") != path or record.get("source_revision",{}).get("sha256") != digest:
        raise ValueError("Authored ideal text proof requires pinned original source.")
    root=Path(root).resolve()
    original=(root/path).resolve()
    if not original.is_relative_to(root/"examples"):
        raise ValueError("Authored text source escaped original examples.")
    graph=verify_owned_text(id,original.read_bytes())
    compare_graphs(graph,parse_text_netlist(record["studio"]["netlist"]))
    return "source_graph_verified"
