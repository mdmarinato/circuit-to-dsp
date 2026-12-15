"""Exercise intake using real vector and raster objects in synthetic PDFs."""

from io import BytesIO
from contextlib import closing
import tempfile
from pathlib import Path
from unittest import TestCase

from PIL import Image
from pypdfium2 import PdfBitmap, PdfDocument, PdfImage, PdfMatrix

from circuit2dsp.converter import ROOT, PdfImportError, analyze, read_pdf_circuit


def scan_pdf(path=ROOT / "examples/vector_rc.pdf"):
    """Rasterize the drawing and discard all vector objects and text."""
    output = BytesIO()
    with PdfDocument(path) as doc, closing(doc[0]) as page, closing(page.render(scale=2)) as bitmap:
        image = bitmap.to_pil().convert("L")
        image.save(output, format="PDF", resolution=144, quality=95)
    return output.getvalue()


def mixed_pdf():
    """Build a vector page with an embedded image, followed by a raster page."""
    output = BytesIO()
    with PdfDocument(ROOT / "examples/vector_rc.pdf") as doc, PdfDocument(scan_pdf()) as scan:
        with closing(doc[0]) as page:
            image = PdfImage.new(doc)
            with closing(PdfBitmap.from_pil(Image.new("RGB", (2, 2), "black"))) as bitmap:
                image.set_bitmap(bitmap)
            image.set_matrix(PdfMatrix(12, 0, 0, 12, 15, 15))
            page.insert_obj(image)
            page.gen_content()
        doc.import_pages(scan)
        doc.save(output)
    return output.getvalue()


class PdfIntakeTests(TestCase):
    def test_pdf_reports_vector_and_selectable_text(self):
        result = analyze(ROOT / "examples/vector_rc.pdf")
        self.assertEqual([page["kind"] for page in result["pages"]], ["vector"])
        self.assertTrue(result["pages"][0]["selectable_text"])
        _, _, pages = read_pdf_circuit(ROOT / "examples/loaded_rc_multipage.pdf")
        self.assertEqual([page["kind"] for page in pages], ["text", "text"])

    def test_image_pages_require_review(self):
        for fixture, kinds, has_text in (
            (scan_pdf(), ["raster"], [False]),
            (mixed_pdf(), ["mixed", "raster"], [True, False]),
        ):
            with self.subTest(kinds=kinds), tempfile.TemporaryDirectory() as directory:
                path = Path(directory) / "upload.pdf"
                path.write_bytes(fixture)
                with self.assertRaisesRegex(PdfImportError, "Image-based schematic content needs review") as blocked:
                    analyze(path)
                pages = blocked.exception.pages
                self.assertEqual([page["kind"] for page in pages], kinds)
                self.assertEqual([page["selectable_text"] for page in pages], has_text)
                self.assertEqual([page["page"] for page in pages], list(range(1, len(pages) + 1)))
                self.assertTrue(all(page["image_objects"] for page in pages))
