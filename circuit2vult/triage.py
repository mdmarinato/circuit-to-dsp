#!/usr/bin/env python3
"""
Stage 0: PDF Triagem
Inspect PDF geometry, extractable text and page metadata.
"""

import json
import sys
from pathlib import Path
from typing import Dict, Any, List

try:
    import pdfplumber
except ImportError:
    print("ERROR: Install pdfplumber with python -m pip install pdfplumber", file=sys.stderr)
    sys.exit(1)


def triage_pdf(pdf_path: Path) -> Dict[str, Any]:
    """
    Inspect the PDF and return a report.
    """
    report = {
        "arquivo": str(pdf_path),
        "vetorial": False,
        "tem_texto": False,
        "num_paginas": 0,
        "tamanho_paginas": [],
        "textos_por_pagina": [],
        "elementos_por_pagina": [],
        "pages": [],
        "avisos": [],
        "erros": []
    }

    try:
        with pdfplumber.open(pdf_path) as pdf:
            report["num_paginas"] = len(pdf.pages)

            for i, page in enumerate(pdf.pages):
                # Tamanho da página
                width, height = page.width, page.height
                report["tamanho_paginas"].append({"pagina": i + 1, "largura": width, "altura": height})

                # Extração de texto
                text = page.extract_text()
                chars = page.chars
                report["tem_texto"] = report["tem_texto"] or bool(text and text.strip())
                report["textos_por_pagina"].append({
                    "pagina": i + 1,
                    "num_chars": len(chars),
                    "tem_texto": bool(text and text.strip()),
                    "preview": text[:200] if text else ""
                })

                # Verifica se há elementos vetoriais (linhas, curvas, retângulos)
                # pdfplumber expõe page.lines, page.curves, page.rects
                lines = getattr(page, 'lines', [])
                curves = getattr(page, 'curves', [])
                rects = getattr(page, 'rects', [])
                images = getattr(page, 'images', [])

                summary = summarize_page(page, text)
                num_vetorial = summary["vector_objects"]
                report["pages"].append(summary)
                report["vetorial"] = report["vetorial"] or (num_vetorial > 0)

                report["elementos_por_pagina"].append({
                    "pagina": i + 1,
                    "linhas": len(lines),
                    "curvas": len(curves),
                    "retangulos": len(rects),
                    "imagens": len(images),
                    "total_vetorial": num_vetorial
                })

                # Avisos
                if not text or not text.strip():
                    report["avisos"].append(f"Page {i+1}: no extractable text")
                if num_vetorial == 0 and len(images) == 0:
                    report["avisos"].append(f"Page {i+1}: no vector elements or images")
                if len(images) > 0:
                    report["avisos"].append(f"Page {i+1}: contains {len(images)} embedded image(s) and may be a scan")

    except Exception as e:
        report["erros"].append(f"Could not open PDF: {e}")
        return report

    # Decisão final
    if not report["vetorial"] and not report["tem_texto"]:
        report["erros"].append("The staged converter requires vector geometry or text. This PDF appears to contain only scanned images.")

    return report


def page_summary(number, vectors, images, text):
    """Report PDF content types independently of schematic recognition."""
    has_text = bool(text and text.strip())
    if images and vectors:
        kind, label = "mixed", "Mixed vector and image"
    elif images:
        kind, label = "raster", "Raster image"
    elif vectors:
        kind, label = "vector", "Vector drawing"
    elif has_text:
        kind, label = "text", "Text only"
    else:
        kind, label = "empty", "Empty"
    return {"page": number, "kind": kind, "label": label, "selectable_text": has_text,
            "vector_objects": vectors, "image_objects": images}


def summarize_page(page, text):
    vectors = len(page.lines) + len(page.curves) + len(page.rects)
    return page_summary(page.page_number, vectors, len(page.images), text)


def main():
    if len(sys.argv) < 2:
        print("Usage: python triage.py <schematic.pdf> [--json]")
        sys.exit(1)

    pdf_path = Path(sys.argv[1])
    if not pdf_path.exists():
        print(f"ERROR: File not found: {pdf_path}", file=sys.stderr)
        sys.exit(1)

    output_json = "--json" in sys.argv

    report = triage_pdf(pdf_path)

    if output_json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        # Output legível
        print(f"=== PDF inspection: {pdf_path.name} ===")
        print(f"Pages: {report['num_paginas']}")
        print(f"Vector geometry: {'YES' if report['vetorial'] else 'NO'}")
        print(f"Text: {'YES' if report['tem_texto'] else 'NO'}")
        print()
        for ep in report["elementos_por_pagina"]:
            print(f"  Page {ep['pagina']}: {ep['linhas']} lines, {ep['curvas']} curves, {ep['retangulos']} rectangles, {ep['imagens']} images")
        print()
        if report["avisos"]:
            print("Warnings:")
            for a in report["avisos"]:
                print(f"  - {a}")
        if report["erros"]:
            print("Errors:")
            for e in report["erros"]:
                print(f"  - {e}")

    # Exit code: 0 = OK para prosseguir, 1 = bloqueado
    sys.exit(1 if report["erros"] else 0)


if __name__ == "__main__":
    main()
