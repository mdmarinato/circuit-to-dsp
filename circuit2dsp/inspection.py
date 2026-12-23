"""Page-scoped schematic inspection. Evidence never authorizes a DSP export."""

from base64 import b64encode
from hashlib import sha256
from io import BytesIO

import pdfplumber
from PIL import Image, ImageOps

from circuit2dsp.inspection_vector import vector_report
from circuit2dsp.monotron_symbols import MONOTRON
from circuit2dsp.inspection_wires import ac_anchor_hints, assign_ports


def inspect_drawing(data, number=1):
    if not 1 <= number <= 20 or not 0 < len(data) <= 10 * 1024 * 1024:
        raise ValueError("Use a drawing up to 10 MB and select a page from 1 to 20.")
    digest = sha256(data).hexdigest()
    pages = 1
    report = None
    feedback_image = None
    if data.startswith(b"%PDF"):
        with pdfplumber.open(BytesIO(data)) as pdf:
            pages = len(pdf.pages)
            if not number <= pages <= 20:
                raise ValueError("Select an existing page in a PDF with up to 20 pages.")
            page = pdf.pages[number - 1]
            if min(page.width, page.height) < 1 or max(page.width, page.height) > 3000:
                raise ValueError("Use a smaller schematic page.")
            if page.lines or page.curves or page.rects or (page.chars and not page.images):
                report = vector_report(page, monotron=digest == MONOTRON and number == 1)
                if not report["components"] and page.images:
                    report = None
            scale = min(3 if report else 2, (2000 if report else 2400) / max(page.width, page.height))
            image = page.to_image(resolution=scale * 72, antialias=True, force_mediabox=True).original
            if report:
                report["bounds"] = list(page.bbox)
    else:
        if number != 1:
            raise ValueError("Images have one page.")
        with Image.open(BytesIO(data), formats=["PNG", "JPEG", "GIF"]) as src:
            if src.width * src.height > 20_000_000 or getattr(src, "n_frames", 1) != 1:
                raise ValueError("Use one still image of up to 20 megapixels.")
            if max(src.size) <= 2100:
                rgba = ImageOps.exif_transpose(src).convert("RGBA")
                feedback_image = Image.new("RGB", rgba.size, "white")
                feedback_image.paste(rgba, mask=rgba.getchannel("A"))
            src.thumbnail((1200, 1200), Image.Resampling.LANCZOS)
            rgba = ImageOps.exif_transpose(src).convert("RGBA")
            image = Image.new("RGB", rgba.size, "white")
            image.paste(rgba, mask=rgba.getchannel("A"))
    if report is None:
        from circuit2dsp.active_feedback import audit_feedback
        from circuit2dsp.inspection_raster import passive_evidence, raster_report

        if min(image.size) < 24:
            raise ValueError("Use a larger image of the circuit.")
        feedback_image = feedback_image or image
        feedback_size = feedback_image.size
        feedback = audit_feedback(feedback_image)
        report = passive_evidence(image)
        if report is None:
            image.thumbnail((1200, 1200))
            report = raster_report(image)
        report["bounds"] = [0, 0, *image.size]
        if feedback is not None:
            def point(original):
                return [round(p*new/old,3) for p,new,old in zip(original,image.size,feedback_size)]
            feedback["path"] = [point(p) for p in feedback["path"]]
            feedback["contacts"] = {role:point(p) for role,p in feedback["contacts"].items()}
            rect = feedback["symbol_bounds"]
            feedback["symbol_bounds"] = point(rect[:2])+point(rect[2:])
            report["feedback_evidence"] = feedback
    assign_ports(report)
    if anchors := ac_anchor_hints(report):
        report["ac_anchor_hints"] = anchors
    for index, item in enumerate(report["components"], 1):
        item["index"] = index
        item["evidence"] = (
            "label and shape"
            if "shape" in item and "id" in item
            else ("shape only" if "shape" in item else "label only")
        )
    preview = BytesIO()
    image.save(preview, format="PNG")
    return {
        **report,
        "schema_version": 1,
        "status": "needs_review",
        "page": number,
        "pages": pages,
        "sha256": digest,
        "preview": b64encode(preview.getvalue()).decode(),
    }
