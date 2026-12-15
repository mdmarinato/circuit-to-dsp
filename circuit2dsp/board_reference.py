"""Find a known catalog photograph without inferring PCB connectivity."""
from hashlib import sha256

import numpy as np

from circuit2dsp.circuit_catalog import load_record


def match_photo(image, reference):
    """Compare a board-shaped region against the published photo's luminance gradients."""
    thumbnail = image.convert("RGB")
    thumbnail.thumbnail((1500, 1500))
    r, g, b = np.asarray(thumbnail, dtype=np.int16).transpose(2, 0, 1)
    green = (g > r+10) & (g > b+10)
    if green.sum() < 2000:
        return False
    # Locate contiguous bands of green solder mask even inside a larger screenshot.
    def spans(profile):
        edges = np.flatnonzero(np.diff(np.r_[0, profile, 0]))
        return zip(edges[::2], edges[1::2])

    def close(region):
        pixels = np.asarray(region.convert("L").resize((17, 12)), dtype=int)
        bits = np.packbits(np.diff(pixels, axis=1) > 0).tobytes()
        return (int.from_bytes(bits, "big") ^ int(reference, 16)).bit_count() <= 20

    if 2.18 < thumbnail.width / thumbnail.height < 2.32 and close(thumbnail):
        return True
    for top, bottom in spans(green.sum(axis=1) > 35):
        if bottom-top < 55:
            continue
        for left, right in spans(green[top:bottom].mean(axis=0) > .1):
            if 2.14 < (right-left)/(bottom-top) < 2.36 and close(thumbnail.crop((left, top, right, bottom))):
                return True
    return False


def identify(image, data):
    images = load_record("cgs26")["images"]
    digest = sha256(data).hexdigest()
    if digest in {images[name]["sha256"] for name in ("board", "schematic")}:
        return {"kind": "catalog_reference", "id": "cgs26", "match": "exact"}
    if digest != images["mixer"]["sha256"] and match_photo(image, images["board"]["difference_hash"]):
        return {"kind": "catalog_reference", "id": "cgs26", "match": "similar"}
    return None
