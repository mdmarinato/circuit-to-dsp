"""Static conditional tests. Each row is a separate network sharing only ground."""
from itertools import product
import json
import math

from scripts.check_bmc054_level_dc import spice
from scripts.check_bmc076_logic import possible


def compare(cases):
    lines = ["BMC076 isolated forced branches"]
    probes, expected = [], []
    for i, (components, nodes) in enumerate(cases):
        tag = f"s{i}_"
        lines.extend(line.replace("@", tag) for line in components)
        probes.extend(tag+n for n in nodes)
        expected.extend(nodes.values())
    got = spice(lines+[".op", ".end"], tuple(probes))
    errors = [abs(x-y) for x, y in zip(got, expected, strict=True)]
    if not errors or not all(e <= 1e-8 for e in errors):
        raise ValueError("DC mismatch")
    return {"compared": len(got), "peak_error_v": max(errors), "limit_v": 1e-8}


def decision(v, threshold):
    if not all(map(math.isfinite, (v, threshold))):
        raise ValueError("Invalid comparison")
    return None if v == threshold else int(v > threshold)


def threshold():
    cases, conflicts, ties = [], 0, 0
    for source, rs, bias in product((-.5, 0., .012, .05, 12/101, .2, 5., 12.),
                                     (0, 10000, 100000), (-2e-10, 0., 2e-10)):
        # Four equal imposed inverting input currents. The common divider occurs once.
        ref = (12-100000*4*bias)/101
        sense = source*100000/(100000+rs)
        cases.append((["V@p @p 0 12", "R@up @p @ref 100k", "R@down @ref 0 1k",
                       f"I@bias @ref 0 {4*bias}", f"V@x @x 0 {source}", "R@in @s 0 100k",
                       f"R@s @x @s {rs}" if rs else "V@s @x @s 0"], {"s": sense, "ref": ref}))
        a, b = decision(sense, ref), decision(sense, .012)
        ties += None in (a, b)
        conflicts += None not in (a, b) and a != b
    return {**compare(cases), "rows": len(cases), "ties": ties, "opposite": conflicts}


def joint(kind, pins):
    """Apply each interpretation to all four channels before taking the union."""
    return set().union(*(possible(kind, tuple(decision(x, ref) for x in pins))
                         for ref in (.012, 12/101)))


def conflicts():
    from scripts.check_bmc076_logic import TABLE
    cases = ambiguous = inflated = 0
    for kind in TABLE:
        for pins in product((0., .012, .05, 12/101, 5.), repeat=4):
            actual = joint(kind, pins)
            merged = tuple(decision(v, .012) if decision(v, .012) == decision(v, 12/101)
                           else None for v in pins)
            naive = possible(kind, merged)
            if not actual <= naive:
                raise ValueError("Lost an admissible interpretation")
            cases += 1
            ambiguous += len(actual) > 1
            inflated += actual != naive
    return {"cases": cases, "ambiguous": ambiguous, "independent_threshold_inflations": inflated}


def receiver(node, rail):
    from scripts.check_bmc071_cd4001_candidate import TABLE
    row = next((r for r in TABLE if r["vdd_v"] == rail), None)
    if not row or not 0 <= node <= rail:
        return None
    if node <= row["VIL_max_v"]:
        return 0
    if node >= row["VIH_min_v"]:
        return 1
    return None


def conditioning():
    cases, unknown = [], 0
    for rail, fraction, drop in product((5., 10., 12., 15.), (-1., 0., .5, .75, 1.), (.5, .8)):
        raw = rail*fraction
        node = max(0., raw-drop)
        lines = [f"V@cmp @raw 0 {raw}", "R@down @n 0 100k"]
        if raw > drop:
            lines.append(f"V@drop @raw @n {drop}")
        cases.append((lines, {"n": node}))
        unknown += receiver(node, rail) is None
    return {**compare(cases), "unknown_CD4001B": unknown, "12V_classified": False}
