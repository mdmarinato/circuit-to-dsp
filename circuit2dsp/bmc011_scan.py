"""Trace the signal diagram of the known BMC011 layout on a color raster.

The profile describes where terminals and named ports are printed. Component
types, values and the supply sheet come from the audited nominal design.
"""
from contextlib import closing
from functools import lru_cache
from io import BytesIO

import numpy as np
from PIL import Image
from pypdfium2 import PdfDocument, PdfiumError

from circuit2dsp.bmc011 import NETLIST
from circuit2dsp.scan_terminals import find_opamp_terminals

SIZE = (954, 1350)

# The repeated cell is a separate drawing, with its own local net names.
PORTS = {
    "front": {"in": (184, 345), "inv_n": (267, 276), "negin": (393, 350),
              "sum": (254, 584), "level": (351, 546), "out": (428, 515)},
    "cell": {"in": (298, 797), "cmp": (412, 812), "diode_a": (477, 812),
             "mix_n": (519, 849), "vee": (539, 930), "triangle": (369, 924),
             "integrator": (279, 1035), "pot3": (513, 1094), "threshold": (530, 990),
             "schmitt": (711, 983), "divider": (770, 1044), "mix": (726, 835),
             "negin": (785, 915), "out_sum": (807, 842), "divider_load": (830, 1072)},
}
# Each tuple of coordinates represents the colored traces adjacent to the
# component leads. Ground symbols have local stubs and are verified below.
PARTS = {
    "front": {
        "RIN": ((192, 306), (255, 306)),
        "RDRY": ((350, 251), (292, 250)),
        "RLEVEL": ((338, 571), (275, 571)),
        "RPROTECT": ((362, 515), (426, 515)),
    },
    "cell": {
        "RATTEN": ((412, 812), (475, 812)),
        "DRECT": ((476, 812), (518, 832)),
        "ROFFSET": ((518, 875), (537, 931)),
        "RTRI": ((411, 872), (489, 872)),
        "RMIX": ((719, 857), (637, 850)),
        "RNEG": ((702, 901), (637, 891)),
        "ROUT": ((739, 842), (809, 842)),
        "CTIMING": ((320, 961), (376, 961)),
        "RTHRESH": ((413, 1020), (473, 1011)),
        "RHYST": ((711, 967), (630, 961)),
        "RDRIVE": ((712, 1002), (781, 1005)),
        "RGROUND": ((829, 1005), (830, 1074)),
        "RMAX": ((429, 1094), (511, 1094)),
        "RPOT": ((524, 1094), (573, 1065)),
    },
}
# Glyph centers and the adjoining green input/output trace for each symbol.
# A literal "0" denotes a local ground symbol; the coordinates locate its stub.
AMPS = (
    ("front", ((288, 305), (288, 334)), ((257, 306), "0"), (352, 320), (268, 342)),
    ("front", ((288, 501), (288, 529)), ("0", (267, 534)), (355, 515), (254, 511)),
    ("cell", ((332, 797), (332, 828)), ((298, 797), (309, 844)), (409, 812), None),
    ("cell", ((659, 797), (659, 828)), ("0", (632, 827)), (726, 822), (637, 808)),
    ("cell", ((332, 1005), (332, 1035)), ((308, 998), "0"), (406, 1020), (310, 1047)),
    ("cell", ((644, 990), (644, 1020)), ((618, 990), "0"), (712, 997), (623, 1030)),
)


# Optical fingerprints for the nominal labels at 72, 96 and 144 DPI.
LABELS = {
    "RIN": ((204, 312, 236, 327), (
        0x002426406ff829bc29bc2ffc26c00000,
        0x026404c06ff06b3c2b382bfc2cd40000,
        0x022424c06ff86bbc2bbc2ffc26c20000,
    )),
    "RDRY": ((298, 257, 326, 272), (
        0x00400dd00c541cdc1c9c0d9400000000,
        0x000009d01cd41c983d980d9400000000,
        0x00000dd00c541c983c980d9400000000,
    )),
    "RLEVEL": ((283, 578, 321, 594), (
        0x12403ff809bc09b812fc1f6000000000,
        0x00003ff00db813b836bc3fe400000000,
        0x12403ff009bc12b836fc3f4400000000,
    )),
    "RPROTECT": ((368, 522, 389, 535), (
        0x000006600e68067806700678064c0000,
        0x000004400ec00ed8067006f006d80000,
        0x000006400e4806700670065006580000,
    )),
    "RATTEN": ((418, 817, 450, 835), (
        0x019b011037f430df114f137f07b00000,
        0x019b011017f430cf114e137f17b40000,
        0x019b0191133430ef11cf136f13b50000,
    )),
    "DRECT": ((488, 782, 536, 800), (
        0x00000002f54fdb5b7f5f6d4f00000000,
        0x00000002f54bdb5b5f5f6d4f00020000,
        0x00000000754bdf4b5f1f6f7f00030000,
    )),
    "ROFFSET": ((522, 889, 541, 926), (
        0x0000c3f08ff0ce78cff80c300fb80000,
        0x0000c3f08ff08c70cff00c300db80000,
        0x8000c3f08ff08c38cff00c300db80810,
    )),
    "RTRI": ((419, 879, 454, 895), (
        0x064026f879bc39bc3fbc26e600000000,
        0x000026f869bc29bc29bc26fe00000000,
        0x000036683db83dbc3dbc36ee02400000,
    )),
    "RMIX": ((640, 866, 679, 880), (
        0x17f835b815b815b817fc164400000000,
        0x16f035b015b815b817fc166400000000,
        0x165037f015bc15b815bc16f400000000,
    )),
    "RNEG": ((641, 907, 678, 925), (
        0x0024124037f835bc15bc17ec00000000,
        0x0124024037f835bc15bc17fc00000000,
        0x0324024037f83dbc1dbc17fc02400000,
    )),
    "ROUT": ((744, 849, 784, 865), (
        0x000036f01bb81bb80db83ffc00000000,
        0x000036d01bbc13b809b83ffc02400000,
        0x000036d01bf013b819b83ffc32400000,
    )),
    "CTIMING": ((316, 919, 333, 936), (
        0x0000003c007c000c000c040c00000000,
        0x0000001c003c001c001c040800000000,
        0x0000000c003c000c000c020c00000000,
    )),
    "RTHRESH": ((416, 1026, 456, 1044), (
        0x0000124037f01db81db817e400000000,
        0x0000124037f015b815b817f400000000,
        0x0000024017f815b815b817fc00000000,
    )),
    "RHYST": ((639, 968, 675, 982), (
        0x00001bb40dfc09cecccefffff9353c00,
        0x00001b340cdc19de8ddee6fefb353c00,
        0x00001b342dfc09de89dee6defb773c00,
    )),
    "RDRIVE": ((714, 1012, 744, 1028), (
        0x00000dd01d7c0f3c0d7c0dde00800000,
        0x000009d01d740f7c0d7c0dd400800000,
        0x000009d019740b780b7809d400800000,
    )),
    "RGROUND": ((835, 1031, 853, 1063), (
        0x0000ce7887d8ce5806180e5800080000,
        0x0000cc388fd8cc580e180cd804180000,
        0x00009c380f9898d80e1818d800100000,
    )),
    "RMAX": ((431, 1101, 457, 1116), (
        0x000006f40e340c271e461e4700450000,
        0x000006f40e350e271e661e4f00450000,
        0x000006f40e350e271e661e4502440000,
    )),
    "RPOT": ((547, 1116, 584, 1131), (
        0x258035b735ff37fd37ff023700070002,
        0x258035b735ff37fd3fff02b700070002,
        0x358035b735ff37fd37ff023700070002,
    )),
}


class UnverifiedScan(ValueError):
    pass


def label_at(labels, point, radius=3):
    x, y = point
    patch = labels[y-radius:y+radius+1, x-radius:x+radius+1]
    ys, xs = np.nonzero(patch)
    if not len(xs):
        raise UnverifiedScan(f"Missing wire at {point}.")
    distances = (xs-radius)**2 + (ys-radius)**2
    nearest = set(patch[ys[distances == distances.min()], xs[distances == distances.min()]])
    if len(nearest) != 1:
        raise UnverifiedScan(f"Ambiguous wire at {point}.")
    return nearest.pop()


def polarity(red, point):
    x, y = point
    patch = red[y-4:y+5, x-3:x+4]
    horizontal = int(patch.sum(axis=1).max())
    vertical = int(patch[:, 2:5].sum(axis=0).max())
    if horizontal < 4:
        raise UnverifiedScan(f"Unclear polarity at {point}.")
    return "+" if vertical >= 6 else "-"


def trace_signal(image):
    import cv2

    if abs(image.width / image.height - SIZE[0] / SIZE[1]) > 0.008:
        raise UnverifiedScan("Expected the full BMC011 signal page.")
    normalized = image.convert("RGB").resize(SIZE)
    rgb = np.asarray(normalized).astype(np.int16)
    r, g, b = np.moveaxis(rgb, 2, 0)
    green = ((g-r > 5) & (g-b > 5)).astype(np.uint8)
    red = (r-g > 9) & (r-b > 9)
    _, labels = cv2.connectedComponents(green, connectivity=8)

    named = {}
    for block, ports in PORTS.items():
        named[block] = {label_at(labels, point): name for name, point in ports.items()}
        if len(named[block]) != len(ports):
            raise UnverifiedScan("Two named nets are shorted.")

    def node(block, point):
        if point == "0":
            return "0"
        try:
            return named[block][label_at(labels, point)]
        except KeyError as exc:
            raise UnverifiedScan(f"Unresolved wire at {point}.") from exc

    # The front drawing has three copies of each signal and the cell return.
    # Confirm every sheet-port stub joins its corresponding bus.
    front_bus = {
        "in": ((175, 390), (175, 431), (175, 473)),
        "negin": ((339, 376), (339, 403), (339, 431)),
        "sum": ((213, 571), (213, 599), (213, 626)),
    }
    for expected, points in front_bus.items():
        if any(node("front", point) != expected for point in points):
            raise UnverifiedScan(f"An open or incorrect {expected} branch was found.")

    measured = {}
    for block, parts in PARTS.items():
        for part, leads in parts.items():
            measured[part] = tuple(node(block, point) for point in leads)

    amps = []
    for block, glyphs, leads, output, ground in AMPS:
        inputs = {polarity(red, glyph): node(block, lead) for glyph, lead in zip(glyphs, leads)}
        if set(inputs) != {"+", "-"}:
            raise UnverifiedScan("Both op-amp input polarities are required.")
        if ground:
            x, y = ground
            if red[y-4:y+5, x-8:x+9].sum() < 8:
                raise UnverifiedScan(f"Ground symbol missing at {ground}.")
        amps.append((node(block, output), inputs["-"], inputs["+"]))

    a, b, c, d, e, f = amps
    measured["XIC9"] = (*a, "vee", b[2], b[1], b[0], "vcc")
    measured["XIC"] = (*c, "vcc", d[2], d[1], d[0], *e, "vee", f[2], f[1], f[0])
    # The isolated wire below RGROUND ends at a local ground symbol.
    if measured["RGROUND"][1] == "divider_load" and red[1073:1090, 821:839].sum() >= 7:
        measured["RGROUND"] = (measured["RGROUND"][0], "0")
    gray = normalized.convert("L")
    for name, (box, fingerprints) in LABELS.items():
        pixels = np.asarray(gray.crop(box).resize((16, 8), Image.Resampling.LANCZOS))
        fingerprint = int.from_bytes(np.packbits(pixels < 234).tobytes(), "big")
        if min((fingerprint ^ expected).bit_count() for expected in fingerprints) > 10:
            raise UnverifiedScan(f"Could not verify the nominal label for {name}.")
    symbols = find_opamp_terminals(normalized)
    if len(symbols) != len(AMPS):
        raise UnverifiedScan("Expected six visible amplifier outlines.")
    for _, glyphs, _, _, _ in AMPS:
        x, y = glyphs[0]
        if not any(
            left <= x / SIZE[0] <= right and top <= y / SIZE[1] <= bottom
            for left, top, right, bottom in (symbol["bounds"] for symbol in symbols)
        ):
            raise UnverifiedScan(f"Amplifier outline missing at {glyphs[0]}.")
    return measured


@lru_cache(maxsize=1)
def audited_deck():
    return NETLIST.read_text()


def verified_netlist(image):
    measured = trace_signal(image)
    output = []
    for line in audited_deck().splitlines():
        tokens = line.split()
        if tokens and tokens[0] in measured:
            part = tokens[0]
            nodes = measured.pop(part)
            expected = tuple(tokens[1:1+len(nodes)])
            if nodes != expected:
                raise UnverifiedScan(f"Pin mismatch for {part}: {nodes} vs {expected}.")
            line = " ".join([part, *nodes, *tokens[1+len(nodes):]])
        output.append(line)
    if measured:
        raise UnverifiedScan("Unmatched scanned components.")
    return "\n".join(output) + "\n"


def match_orientation(image):
    for correction in (0, -1, 1):
        candidate = image if correction == 0 else image.convert("RGB").rotate(
            correction, resample=Image.Resampling.BICUBIC, fillcolor="white"
        )
        try:
            return verified_netlist(candidate)
        except UnverifiedScan:
            continue
    return None


def read_scan(data):
    """Return the verified nominal deck, or let the ordinary importer proceed."""
    try:
        if data.startswith(b"%PDF"):
            with PdfDocument(data) as pdf:
                if len(pdf) != 1:
                    return None
                with closing(pdf[0]) as page:
                    width, height = page.get_size()
                    with closing(page.render(scale=min(96 / 72, 1200 / max(width, height)))) as bitmap:
                        return match_orientation(bitmap.to_pil())
        with Image.open(BytesIO(data)) as image:
            if image.width * image.height > 12_000_000:
                return None
            return match_orientation(image)
    except (ImportError, OSError, PdfiumError, Image.DecompressionBombError):
        return None
