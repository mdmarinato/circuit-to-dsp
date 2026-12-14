#!/usr/bin/env python3
"""
Stage 1: Extract PDF geometry and text
Extrai geometria (linhas, curvas, retângulos) e textos com coordenadas.
Save the extracted data as structured JSON for the later stages.
"""

import json
import sys
from pathlib import Path
from typing import Dict, Any, List, Tuple
from dataclasses import dataclass, asdict

try:
    import pdfplumber
except ImportError:
    print("ERROR: Install pdfplumber with python -m pip install pdfplumber", file=sys.stderr)
    sys.exit(1)


@dataclass
class Point:
    x: float
    y: float


@dataclass
class BBox:
    x0: float
    y0: float
    x1: float
    y1: float

    def center(self) -> Point:
        return Point((self.x0 + self.x1) / 2, (self.y0 + self.y1) / 2)

    def contains(self, p: Point) -> bool:
        return self.x0 <= p.x <= self.x1 and self.y0 <= p.y <= self.y1

    def distance_to(self, p: Point) -> float:
        cx, cy = self.center().x, self.center().y
        return ((cx - p.x) ** 2 + (cy - p.y) ** 2) ** 0.5


@dataclass
class TextElement:
    text: str
    x0: float
    y0: float
    x1: float
    y1: float
    page: int
    fontname: str = ""
    size: float = 0.0


@dataclass
class LineElement:
    x0: float
    y0: float
    x1: float
    y1: float
    page: int
    width: float = 1.0


@dataclass
class CurveElement:
    x0: float
    y0: float
    x1: float
    y1: float
    cx0: float
    cy0: float
    cx1: float
    cy1: float
    page: int
    width: float = 1.0


@dataclass
class RectElement:
    x0: float
    y0: float
    x1: float
    y1: float
    page: int
    width: float = 1.0


def extract_page(page, page_num: int) -> Dict[str, Any]:
    """Extract the elements of one PDF page."""

    # Textos
    texts = []
    for char in page.chars:
        texts.append(TextElement(
            text=char.get("text", ""),
            x0=char.get("x0", 0),
            y0=char.get("y0", 0),
            x1=char.get("x1", 0),
            y1=char.get("y1", 0),
            page=page_num,
            fontname=char.get("fontname", ""),
            size=char.get("size", 0)
        ))

    # Agrupa chars em palavras/linhas de texto mais coerentes
    # pdfplumber já faz isso com extract_words()
    words = []
    for word in page.extract_words():
        words.append(TextElement(
            text=word.get("text", ""),
            x0=word.get("x0", 0),
            y0=word.get("top", 0),  # pdfplumber usa 'top' para y0
            x1=word.get("x1", 0),
            y1=word.get("bottom", 0),  # 'bottom' para y1
            page=page_num,
            fontname="",
            size=word.get("size", 0)
        ))

    # Linhas
    lines = []
    for line in getattr(page, 'lines', []):
        lines.append(LineElement(
            x0=line.get("x0", 0),
            y0=line.get("y0", 0),
            x1=line.get("x1", 0),
            y1=line.get("y1", 0),
            page=page_num,
            width=line.get("width", 1.0)
        ))

    # Curvas
    curves = []
    for curve in getattr(page, 'curves', []):
        curves.append(CurveElement(
            x0=curve.get("x0", 0),
            y0=curve.get("y0", 0),
            x1=curve.get("x1", 0),
            y1=curve.get("y1", 0),
            cx0=curve.get("cx0", 0),
            cy0=curve.get("cy0", 0),
            cx1=curve.get("cx1", 0),
            cy1=curve.get("cy1", 0),
            page=page_num,
            width=curve.get("width", 1.0)
        ))

    # Retângulos
    rects = []
    for rect in getattr(page, 'rects', []):
        rects.append(RectElement(
            x0=rect.get("x0", 0),
            y0=rect.get("y0", 0),
            x1=rect.get("x1", 0),
            y1=rect.get("y1", 0),
            page=page_num,
            width=rect.get("width", 1.0)
        ))

    # Imagens
    images = []
    for img in getattr(page, 'images', []):
        images.append({
            "x0": img.get("x0", 0),
            "y0": img.get("y0", 0),
            "x1": img.get("x1", 0),
            "y1": img.get("y1", 0),
            "page": page_num,
            "width": img.get("width", 0),
            "height": img.get("height", 0)
        })

    return {
        "page": page_num,
        "width": page.width,
        "height": page.height,
        "texts_chars": [asdict(t) for t in texts],
        "texts_words": [asdict(t) for t in words],
        "lines": [asdict(l) for l in lines],
        "curves": [asdict(c) for c in curves],
        "rects": [asdict(r) for r in rects],
        "images": images
    }


def extract_pdf(pdf_path: Path) -> Dict[str, Any]:
    """Extrai tudo do PDF e retorna estrutura JSON."""
    result = {
        "arquivo": str(pdf_path),
        "num_paginas": 0,
        "paginas": []
    }

    with pdfplumber.open(pdf_path) as pdf:
        result["num_paginas"] = len(pdf.pages)
        for i, page in enumerate(pdf.pages):
            page_data = extract_page(page, i + 1)
            result["paginas"].append(page_data)

    return result


def main():
    if len(sys.argv) < 3:
        print("Usage: python extract.py <schematic.pdf> <output.json>")
        sys.exit(1)

    pdf_path = Path(sys.argv[1])
    out_path = Path(sys.argv[2])

    if not pdf_path.exists():
        print(f"ERROR: File not found: {pdf_path}", file=sys.stderr)
        sys.exit(1)

    # Cria diretório de saída se não existir
    out_path.parent.mkdir(parents=True, exist_ok=True)

    print(f"Extracting: {pdf_path}")
    data = extract_pdf(pdf_path)

    # Summary statistics
    total_lines = sum(len(p["lines"]) for p in data["paginas"])
    total_curves = sum(len(p["curves"]) for p in data["paginas"])
    total_rects = sum(len(p["rects"]) for p in data["paginas"])
    total_words = sum(len(p["texts_words"]) for p in data["paginas"])

    print(f"  Pages: {data['num_paginas']}")
    print(f"  Lines: {total_lines}")
    print(f"  Curves: {total_curves}")
    print(f"  Rectangles: {total_rects}")
    print(f"  Words: {total_words}")

    with open(out_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

    print(f"Written to: {out_path}")


if __name__ == "__main__":
    main()