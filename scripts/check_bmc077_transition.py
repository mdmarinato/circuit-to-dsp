"""Settled subwords during single-toggle transitions, with no channel priority."""
from itertools import permutations


def subwords(start, stop):
    if not all(type(x) is int and 0 <= x < 64 for x in (start, stop)):
        raise ValueError("Invalid code")
    fixed = 63 ^ (start ^ stop)
    return [i for i in range(64) if (i & fixed) == (start & fixed)]


def orders(start, stop):
    changed = [1 << i for i in range(6) if (start ^ stop) & (1 << i)]
    for order in permutations(changed):
        trace = [start]
        for toggle in order:
            trace.append(trace[-1] ^ toggle)
        yield trace


def measure():
    edges = [(a, b) for i in range(63) for a, b in ((i, i+1), (i+1, i))]
    return [{"start": a, "stop": b, "possibilities": subwords(a, b),
             "orders": sum(1 for _ in orders(a, b))} for a, b in edges]
