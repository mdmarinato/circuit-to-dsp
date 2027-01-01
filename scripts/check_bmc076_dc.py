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
        if any(line.startswith("R") and len(line.split()) != 4 for line in components):
            raise ValueError("Resistor needs two nodes and a value")
        lines.extend(line.replace("@", tag) for line in components)
        probes.extend(tag+n for n in nodes)
        expected.extend(nodes.values())
    got = spice(lines+[".op", ".end"], tuple(probes))
    errors = [abs(x-y) for x, y in zip(got, expected, strict=True)]
    if not errors or not all(e <= 1e-8 for e in errors):
        j = errors.index(max(errors))
        raise ValueError(f"DC mismatch at {probes[j]}: {got[j]} vs {expected[j]}")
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


def fanout():
    cases, split_errors = [], []
    for count, source, current in product((1, 3), (0., 1., 5.), (-1e-6, 0., 1e-6)):
        # Imposed current at the cathode, diode open. A signed result outside
        # the rail is a demand only, never an admitted input condition.
        lines = ["R@down @n 0 100k", f"I@source 0 @n {source*1e-6}"]
        lines.extend(f"I@load{i} @n 0 {current}" for i in range(count))
        v = (source*1e-6-count*current)*100000
        cases.append((lines, {"n": v}))
        if count == 3:
            split_errors.append(abs(v-(source*1e-6-current)*100000))
    return {**compare(cases), "peak_missing_fanout_v": max(split_errors)}


def output():
    from scripts.check_bmc071_cd4001_candidate import TABLE
    from scripts.check_bmc071_output_demand import ref
    cases, excess, above = [], 0, 0
    conditions = [(r["output_high_test_v"], r["source_current_min_25c_a"]) for r in TABLE]
    for (q, minimum), led, load in product(conditions+[(0, None), (12, None)], (1.7, 2.2),
                                            (None, 1000, 10000, 100000)):
        v, _, _, demand = ref(q, led, load)
        lines = [f"V@q @drive 0 {q}", "V@s @drive @q 0", "R@a @q @out 2700",
                 "R@b @out 0 2200", "H@amps @ma 0 V@s 1000"]
        if q > led:
            lines.extend(["R@led @q @led 1k", f"V@led @led 0 {led}"])
        if load:
            lines.append(f"R@load @out 0 {load}")
        cases.append((lines, {"out": v, "ma": 1000*demand}))
        excess += minimum is not None and demand > minimum
        above += q == 12 and v > 5
    return {**compare(cases), "rows": len(cases), "above_CD4001B_25C_minimum": excess,
            "forced_12V_above_5V": above, "measured_output_known": False}


def rails():
    cases = []
    for pos, neg in product((0., .001, .01), repeat=2):
        vp = (12-10*pos)/(1+10/101000)
        lines = ["V@p @rawp 0 12", "V@m @rawm 0 -12", "R@p @rawp @p 10", "R@m @rawm @m 10",
                 "R@top @p @ref 100k", "R@bot @ref 0 1k", "C@bp @p 0 10u", "C@bm 0 @m 10u",
                 "C@logic @p 0 10n", "C@pos @p 0 10n", "C@neg @m 0 10n",
                 f"I@p @p 0 {pos}", f"I@m 0 @m {neg}"]
        cases.append((lines, {"p": vp, "m": -12+10*neg, "ref": vp/101}))
    return {**compare(cases), "rail_pairs": len(cases), "dynamic_rejection_known": False}


def joined():
    """Only the counterfactual that every high gate reaches the filtered rail."""
    from scripts.check_bmc076_logic import TABLE, BINARY, settled
    from scripts.check_bmc071_output_demand import ref
    cases, max_drop = [], 0.
    loads = (1000, 10000, 100000)
    for kind, word in product(TABLE, BINARY):
        outputs = settled(kind, word)
        conductance = 1/101000
        lines = ["V@p @raw 0 12", "R@p @raw @p 10", "R@a @p @ref 100k", "R@b @ref 0 1k"]
        for i, (high, load) in enumerate(zip(outputs, loads, strict=True)):
            q = "@p" if high else "0"
            lines.extend([f"R@series{i} {q} @out{i} 2700", f"R@shunt{i} @out{i} 0 2200",
                          f"R@load{i} @out{i} 0 {load}"])
            if high:
                conductance += 1/1000 + 1/(2700+1/(1/2200+1/load))
                lines.extend([f"R@led{i} @p @led{i} 1k", f"V@led{i} @led{i} 0 2.2"])
        vp = (12+10*sum(outputs)*2.2/1000)/(1+10*conductance)
        max_drop = max(max_drop, 12-vp)
        nodes = {f"out{i}": ref(high*vp, 2.2, loads[i])[0] for i, high in enumerate(outputs)}
        cases.append((lines, {**nodes, "p": vp, "ref": vp/101}))
    return {**compare(cases), "words": len(cases), "max_filtered_rail_drop_v": max_drop,
            "actual_chip_currents_included": False}


def measure():
    return {"threshold": threshold(), "choices": conflicts(), "receivers": conditioning(),
            "fanout": fanout(), "terminal": output(), "supply": rails(), "coupled": joined(),
            "whole_circuit_DSP_qualified": False, "physical_qualified": False}


if __name__ == "__main__":
    print(json.dumps(measure(), indent=2, allow_nan=False))
