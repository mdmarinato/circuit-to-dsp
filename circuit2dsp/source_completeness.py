"""Catalog source-completeness verification, separate from physical fidelity."""
from hashlib import sha256
from pathlib import Path

from circuit2dsp.circuit_graph import parse_netlist, to_netlist
from circuit2vult.kicad_attenuator import inspect_attenuator, project_attenuator

# Independently reviewed facts from the pinned full native schematic. No
# extra source components are inferred, and the two switch contacts remain NC.
LEN_POPP_SOURCE = {
    "url": "https://raw.githubusercontent.com/Len42/Synth/df2c9bce0b41f2facde5b948054e239a5dcf9d07/misc/Attenuator/Attenuator.kicad_sch",
    "sha256": "ba19951dba0c65584dc760a07a2ba7da532219d5e3850cdfbf3ce727d180230a",
}
LEN_POPP_PROFILE = "len-popp-attenuator-native-2024-v1"
_EXPECTED_VALUES = {"R1": {"literal": "10K", "ohms": 10000.},
                    "R2": {"literal": "10K", "ohms": 10000.},
                    "R3": {"literal": "1K2", "ohms": 1200.}}
_CONNECTED = {
    frozenset(("J1.S", "J2.S", "R3.2")),
    frozenset(("J1.T", "R1.1")),
    frozenset(("J2.T", "R2.2")),
    frozenset(("R1.2", "R2.1", "R3.1")),
}
_NC = {"J1.TN", "J2.TN"}


def verify_len_popp_topology(xml_data):
    """Verify every source contact and component against an independent pinned contract."""
    evidence = inspect_attenuator(xml_data)
    if evidence is None or evidence["resistors"] != _EXPECTED_VALUES:
        raise ValueError("Pinned Len Popp resistor identities or values do not match.")
    connected = {}
    nc = set()
    for contact in evidence["contacts"]:
        identity = contact["ref"] + "." + contact["pin"]
        if contact["type"] == "passive+no_connect":
            nc.add(identity)
        else:
            connected.setdefault(contact["net"], set()).add(identity)
    if set(map(frozenset, connected.values())) != _CONNECTED or nc != _NC:
        raise ValueError("Pinned Len Popp full contact partition does not match.")
    if evidence["shunt_resistor"] != "R3" or {
            row["jack"]: row["series_resistor"] for row in evidence["tip_options"]
    } != {"J1": "R1", "J2": "R2"}:
        raise ValueError("Pinned Len Popp terminal assignments do not match.")
    return evidence


def record_completeness(record, root):
    """Only explicit, recognized and reproducible source graph proofs may be marked complete."""
    contract = record.get("source_completeness")
    if contract is None:
        return "unassessed"
    if not isinstance(contract, dict):
        raise ValueError("Malformed source completeness record.")
    state = contract.get("status")
    if state in {"partial", "unassessed"}:
        return state
    if state != "source_graph_verified":
        raise ValueError("Unrecognized full-source completeness proof.")
    from circuit2dsp.owned_source_contracts import PROFILE, verify_owned_record
    from circuit2dsp.owned_text_contracts import PROFILE as TEXT_PROFILE, verify_owned_text_record
    if contract.get("profile") == TEXT_PROFILE:
        return verify_owned_text_record(record, root)
    if contract.get("profile") == PROFILE:
        return verify_owned_record(record, root)
    if contract.get("profile") != LEN_POPP_PROFILE:
        raise ValueError("Unrecognized full-source completeness proof.")
    if (record.get("source_asset") != LEN_POPP_SOURCE["url"]
            or record.get("source_revision", {}).get("sha256") != LEN_POPP_SOURCE["sha256"]):
        raise ValueError("Complete source proof is bound to the pinned native revision.")
    # Only the declared authored pin-fact fixture, not a URL or arbitrary path.
    relative = "fixtures/len-popp/attenuator-contacts.xml"
    if contract.get("contact_fixture") != relative:
        raise ValueError("Missing pinned complete-source contact fixture.")
    path = (Path(root) / relative).resolve()
    if not path.is_relative_to(Path(root).resolve() / "fixtures" / "len-popp"):
        raise ValueError("Contact fixture escapes its source evidence directory.")
    data = path.read_bytes()
    if sha256(data).hexdigest() != contract.get("contact_fixture_sha256"):
        raise ValueError("Complete-source contact fixture digest does not match.")
    evidence = verify_len_popp_topology(data)
    # Compare the actual catalog netlist, in source pin order, to the complete
    # three-resistor projection. The additional load is a declared assumption.
    projected, _ = project_attenuator(evidence, "J1", 100000)
    studio = record.get("studio", {})
    if not isinstance(studio.get("netlist"), str):
        raise ValueError("Complete source requires an explicit catalog signal model.")
    if to_netlist(parse_netlist(studio["netlist"])) != to_netlist(projected):
        raise ValueError("Catalog projection does not preserve all source resistors and load.")
    return state
