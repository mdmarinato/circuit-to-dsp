"""CIN is one variable shared by three gates. No analog decision is implicit."""
import itertools

# Rows indexed by (CIN, local bit), from the named Boolean operations.
TABLE = {"AND": "0001", "OR": "0111", "XOR": "0110",
         "NAND": "1110", "NOR": "1000", "XNOR": "1001"}
BINARY = tuple(itertools.product((0, 1), repeat=4))


def settled(kind, word):
    if kind not in TABLE or len(word) != 4 or any(type(x) is not int or x not in (0, 1) for x in word):
        raise ValueError("Expected CIN and three binary inputs")
    return tuple(int(TABLE[kind][2*word[0]+x]) for x in word[1:])


TERNARY = tuple(itertools.product((0, 1, None), repeat=4))


def possible(kind, observation, evaluate=settled):
    if len(observation) != 4 or any(v is not None and (type(v) is not int or v not in (0, 1))
                                    for v in observation):
        raise ValueError("Invalid observation")
    return {evaluate(kind, row) for row in BINARY
            if all(v is None or v == bit for v, bit in zip(observation, row, strict=True))}


def audit(evaluate=settled):
    masks = {}
    for kind in TABLE:
        masks[kind] = []
        for observation in TERNARY:
            joint = possible(kind, observation, evaluate)
            masks[kind].append(sum(1 << (4*a+2*b+c) for a, b, c in joint))
    return masks
