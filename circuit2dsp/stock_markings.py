"""Read a single upright component crop into a reviewable stock suggestion."""

from io import BytesIO
import re
import subprocess

from PIL import ImageOps


_IC = re.compile(r"(?:TL0[678][124]|LM[0-9]{3,4}|NE(?:55[56]|553[24])|"
                 r"CD4[0-9]{3}|74(?:HC|HCT|LS)[0-9]{2,3}|OPA[0-9]{3,4}|"
                 r"MCP6[0-9]{3}|JRC[0-9]{4})[A-Z]{0,4}")
_DIODE = re.compile(r"(?:1N(?:4148|914|400[1-7]|581[7-9])|BAT(?:41|43|46|54|85))[A-Z]{0,2}")


def _decode(token, mode):
    code = token.upper()
    if mode == "chip":
        # Tesseract often reads the fixed zero in TL07x as the letter O.
        model = re.sub(r"^TLO(?=[678][124])", "TL0", code)
        if _IC.fullmatch(model):
            return "IC", model, "O read as 0 in TL prefix" if model != code else "IC marking"
        if _DIODE.fullmatch(code):
            return "D", code, "diode marking"
    elif mode == "smd":
        if re.fullmatch(r"[1-9][0-9]{1,2}[0-6]", code):
            ohms = int(code[:-1]) * 10 ** int(code[-1])
            return "R", str(ohms), "SMD code in ohms"
        if len(code) in (3, 4) and re.fullmatch(r"[0-9]*R[0-9]+", code):
            whole, fraction = code.split("R")
            if int(whole + fraction):
                return "R", (whole or "0") + "." + fraction, "decimal R in ohms"
    elif mode == "capacitor":
        if re.fullmatch(r"[1-9][0-9][0-6][JKM]?", code):
            pf = int(code[:2]) * 10 ** int(code[2])
            return "C", f"{pf}p", "capacitor code in pF"
    return None


def read_markings(image, mode):
    """Use one bounded OCR pass. Multiple candidates require a tighter crop."""
    if mode not in ("chip", "smd", "capacitor"):
        raise ValueError("Choose chip, smd or capacitor.")
    if image.width * image.height > 16_000_000:
        raise ValueError("Use a crop up to 16 megapixels.")
    gray = image.convert("L")
    gray.thumbnail((1600, 900))
    low, high = gray.getextrema()
    if high - low < 16:
        return []
    gray = ImageOps.autocontrast(gray)
    if gray.resize((1, 1)).getpixel((0, 0)) < 128:
        gray = ImageOps.invert(gray)
    data = BytesIO()
    gray.save(data, "PNG")
    try:
        result = subprocess.run(["tesseract", "stdin", "stdout", "--psm", "6", "tsv"],
                                input=data.getvalue(), capture_output=True, timeout=5, check=True)
    except (OSError, subprocess.SubprocessError) as exc:
        raise ValueError("OCR unavailable. Check Tesseract or enter the marking manually.") from exc
    if len(result.stdout) > 65536:
        return []
    suggestions = []
    for line in result.stdout.decode().splitlines():
        fields = line.split("\t", 11)
        if len(fields) != 12 or fields[0] != "5":
            continue
        token = fields[-1]
        decoded = _decode(token, mode)
        if not decoded:
            if mode != "chip":
                return []  # Never interpret a fragment of a split numeric marking.
            continue
        if not float(fields[-2]) >= 70:
            return []
        kind, value, meaning = decoded
        suggestions.append(dict(kind=kind, value=value, evidence=f"{token} ({meaning})"))
    return suggestions if len(suggestions) == 1 else []
