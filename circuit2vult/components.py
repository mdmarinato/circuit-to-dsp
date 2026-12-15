#!/usr/bin/env python3
"""Detect designators, values, symbol bounds and IC pins in extracted PDF data."""

import json
import re
import sys
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass, asdict, field
from collections import defaultdict


@dataclass
class Component:
    designador: str
    tipo: str              # 'R', 'C', 'D', 'Q', 'F', 'IC', 'VR', 'L', 'JP', 'X', 'OUTROS'
    valor: str             # Raw label, such as 10k or LM324
    unidade: str           # Normalized unit, empty when inapplicable
    valor_normalizado: float  # Numeric value in base units
    pagina: int
    bbox_texto: List[float]  # Designator text bounds
    bbox_simbolo: Optional[List[float]] = None  # Associated symbol bounds
    pinos: List[Dict[str, Any]] = field(default_factory=list)  # IC pins with number, name and coordinates
    confianca: float = 1.0
    observacoes: str = ""


# Type prefix followed by a number.
DESIGNADOR_PATTERN = re.compile(r'^([A-Z]+)(\d+)$')

# Map designator prefixes to canonical types.
TIPO_MAP = {
    'R': 'R',      # Resistor
    'VR': 'VR',    # Potentiometer or variable resistor
    'C': 'C',      # Capacitor
    'D': 'D',      # Diode
    'Q': 'Q',      # Bipolar transistor
    'F': 'F',      # FET/JFET/MOSFET
    'IC': 'IC',    # Integrated circuit
    'U': 'IC',     # Alternate IC prefix
    'L': 'L',      # Inductor
    'T': 'L',      # Treat transformers as inductors.
    'JP': 'JP',    # Jumper
    'J': 'JP',     # Connector
    'P': 'JP',     # Plug
    'X': 'X',      # Crystal or oscillator
    'Y': 'X',      # Crystal
    'SW': 'SW',    # Switch
    'S': 'SW',     # Switch
    'FU': 'FU',    # Fuse
    'F': 'F',      # Context distinguishes fuses from FETs.
    'TP': 'TP',    # Test point
    'LED': 'LED',  # LED
}

VALOR_PATTERN = re.compile(
    r'^([\d.]+)\s*([kKMGTmunp]?)([ΩFHVAs]?)$', re.IGNORECASE
)

# Scale factors for engineering suffixes
UNIDADE_MULT = {
    '': 1,
    'k': 1e3, 'K': 1e3,
    'M': 1e6,
    'G': 1e9,
    'T': 1e12,
    'm': 1e-3,
    'u': 1e-6, 'µ': 1e-6,
    'n': 1e-9,
    'p': 1e-12,
}

UNIDADE_BASE = {
    'Ω': 'ohm', 'R': 'ohm',
    'F': 'farad', 'C': 'farad',
    'H': 'henry', 'L': 'henry',
    'V': 'volt',
    'A': 'ampere',
    's': 'second',
    'Hz': 'hertz',
}


def parse_valor(valor_str: str) -> Tuple[float, str]:
    """Parse a label into a base value and unit. Return zero and an empty unit on failure."""
    valor_str = valor_str.strip().replace(',', '.')
    
    valor_str = re.sub(r"^[0-9.]+V(?=[0-9])", "", valor_str, flags=re.I)
    valor_str = valor_str.replace("µ", "u").replace("μ", "u")
    m = VALOR_PATTERN.match(valor_str)
    if m:
        num_str, prefix, unit = m.groups()
        try:
            num = float(num_str)
            mult = UNIDADE_MULT.get(prefix, UNIDADE_MULT.get(prefix.lower(), 1))
            base_unit = UNIDADE_BASE.get(unit.upper(), unit.lower() if unit else "")
            return num * mult, base_unit
        except ValueError:
            pass
    
    # Preserve model identifiers such as LM324 and 2SK433.
    return 0.0, ""


def inferir_tipo(designador: str, valor: str) -> str:
    """Infer the part type from its designator and value."""
    m = DESIGNADOR_PATTERN.match(designador.upper())
    if not m:
        return 'OUTROS'
    
    prefixo = m.group(1)
    
    # Distinguish potentiometers from voltage sources.
    if prefixo == 'VR':
        return 'VR'
    if prefixo == 'V':
        if any(kw in valor.upper() for kw in ['V', 'VOLT', 'DC', 'AC']):
            return 'V'  # Voltage source
        return 'VR'  # Likely a potentiometer
    
    # Use the value to distinguish a fuse from a FET.
    if prefixo == 'F':
        if any(kw in valor.upper() for kw in ['A', 'AMP', 'FUSE', 'FUSÍVEL']):
            return 'FU'
        return 'F'  # FET/JFET/MOSFET
    
    return TIPO_MAP.get(prefixo, 'OUTROS')


def agrupar_chars_em_palavras(chars: List[Dict], max_dist_x: float = 5.0, max_dist_y: float = 3.0) -> List[Dict]:
    """Group adjacent characters when the PDF has no word records."""
    if not chars:
        return []
    
    # Sort by row, then column.
    chars_sorted = sorted(chars, key=lambda c: (c['y0'], c['x0']))
    
    palavras = []
    atual = [chars_sorted[0]]
    
    for c in chars_sorted[1:]:
        ultimo = atual[-1]
        if abs(c['y0'] - ultimo['y0']) < max_dist_y and c['x0'] - ultimo['x1'] < max_dist_x:
            atual.append(c)
        else:
            texto = ''.join(ch['text'] for ch in atual)
            x0 = min(ch['x0'] for ch in atual)
            y0 = min(ch['y0'] for ch in atual)
            x1 = max(ch['x1'] for ch in atual)
            y1 = max(ch['y1'] for ch in atual)
            palavras.append({
                'text': texto,
                'x0': x0, 'y0': y0, 'x1': x1, 'y1': y1,
                'size': sum(ch.get('size', 0) for ch in atual) / len(atual)
            })
            atual = [c]
    
    if atual:
        texto = ''.join(ch['text'] for ch in atual)
        x0 = min(ch['x0'] for ch in atual)
        y0 = min(ch['y0'] for ch in atual)
        x1 = max(ch['x1'] for ch in atual)
        y1 = max(ch['y1'] for ch in atual)
        palavras.append({
            'text': texto,
            'x0': x0, 'y0': y0, 'x1': x1, 'y1': y1,
            'size': sum(ch.get('size', 0) for ch in atual) / len(atual)
        })
    
    return palavras


def encontrar_valor_proximo(designador_bbox: List[float], palavras: List[Dict], max_dist: float = 30.0, prefix: str = "") -> Optional[str]:
    """Find the closest plausible value for a designator."""
    dx = (designador_bbox[0] + designador_bbox[2]) / 2
    dy = (designador_bbox[1] + designador_bbox[3]) / 2
    
    candidatos = []
    for p in palavras:
        px = (p['x0'] + p['x1']) / 2
        py = (p['y0'] + p['y1']) / 2
        dist = ((px - dx) ** 2 + (py - dy) ** 2) ** 0.5
        if dist <= max_dist:
            # Prefer text below or to the right and exclude other designators.
            texto = p['text'].strip()
            if prefix == "C":
                # Capacitance may follow the voltage rating on the same label.
                cap = re.fullmatch(r"(?:[0-9.]+V)?([0-9.]+(?:[pnuµμm]F?|F))", texto, re.I)
                if not cap:
                    continue
                # Prefer annotations in the same column over nearby unrelated parts.
                dist += abs(px - dx)
            if texto and not DESIGNADOR_PATTERN.match(texto.upper()):
                candidatos.append((dist, texto))
    
    if candidatos:
        candidatos.sort(key=lambda x: x[0])
        return candidatos[0][1]
    return None


def associar_simbolo(designador_bbox: List[float], linhas: List[Dict], curvas: List[Dict], 
                     retangulos: List[Dict], max_dist: float = 25.0) -> Optional[List[float]]:
    """Estimate the symbol bounds from nearby drawing elements."""
    dx = (designador_bbox[0] + designador_bbox[2]) / 2
    dy = (designador_bbox[1] + designador_bbox[3]) / 2
    
    elementos_perto = []
    
    for elem_list in [linhas, curvas, retangulos]:
        for elem in elem_list:
            ex = (elem['x0'] + elem['x1']) / 2
            ey = (elem['y0'] + elem['y1']) / 2
            dist = ((ex - dx) ** 2 + (ey - dy) ** 2) ** 0.5
            if dist <= max_dist:
                elementos_perto.append(elem)
    
    if not elementos_perto:
        return None
    
    x0 = min(e['x0'] for e in elementos_perto)
    y0 = min(e['y0'] for e in elementos_perto)
    x1 = max(e['x1'] for e in elementos_perto)
    y1 = max(e['y1'] for e in elementos_perto)
    
    return [x0, y0, x1, y1]


def extrair_pinos_ic(designador: str, bbox_simbolo: List[float], 
                     linhas: List[Dict], palavras: List[Dict]) -> List[Dict]:
    """Look for pin numbers around an IC symbol."""
    if not bbox_simbolo:
        return []
    
    x0, y0, x1, y1 = bbox_simbolo
    margin = 15
    area_x0, area_y0 = x0 - margin, y0 - margin
    area_x1, area_y1 = x1 + margin, y1 + margin
    
    pinos = []
    for p in palavras:
        px = (p['x0'] + p['x1']) / 2
        py = (p['y0'] + p['y1']) / 2
        if area_x0 <= px <= area_x1 and area_y0 <= py <= area_y1:
            texto = p['text'].strip()
            # Consider one- and two-digit pin numbers.
            if texto.isdigit():
                num = int(texto)
                if 1 <= num <= 64:
                    pinos.append({"num": num, "x": px, "y": py, "nome": ""})
    
    pinos.sort(key=lambda p: p['num'])
    return pinos


def detectar_componentes(extract_json: Dict[str, Any]) -> List[Component]:
    """Detect component designators, values, symbols and pins."""
    componentes = []
    designadores_vistos = set()
    
    for page_data in extract_json["paginas"]:
        page_num = page_data["page"]
        
        palavras = page_data.get("texts_words", [])
        if not palavras:
            palavras = agrupar_chars_em_palavras(page_data.get("texts_chars", []))
        
        linhas = page_data.get("lines", [])
        curvas = page_data.get("curves", [])
        retangulos = page_data.get("rects", [])
        
        # Collect all designators before matching labels.
        designadores_pagina = []
        for p in palavras:
            texto = p['text'].strip().upper()
            m = DESIGNADOR_PATTERN.match(texto)
            if m:
                designador = m.group(1) + m.group(2)
                if designador not in designadores_vistos:
                    designadores_vistos.add(designador)
                    designadores_pagina.append({
                        'designador': designador,
                        'bbox': [p['x0'], p['y0'], p['x1'], p['y1']],
                        'prefixo': m.group(1)
                    })
        
        # Match each designator with its value, symbol and pins.
        for d in designadores_pagina:
            designador = d['designador']
            bbox_texto = d['bbox']
            
            valor_str = extract_json.get("instrument_labels", {}).get(designador)
            if not valor_str:
                valor_str = encontrar_valor_proximo(bbox_texto, palavras, prefix=d["prefixo"]) or ""
            valor_norm, unidade = parse_valor(valor_str)
            
            tipo = inferir_tipo(designador, valor_str)
            
            bbox_simbolo = associar_simbolo(bbox_texto, linhas, curvas, retangulos)
            
            pinos = []
            if tipo == 'IC' and bbox_simbolo:
                pinos = extrair_pinos_ic(designador, bbox_simbolo, linhas, palavras)
            
            comp = Component(
                designador=designador,
                tipo=tipo,
                valor=valor_str,
                unidade=unidade,
                valor_normalizado=valor_norm,
                pagina=page_num,
                bbox_texto=bbox_texto,
                bbox_simbolo=bbox_simbolo,
                pinos=pinos,
                confianca=0.9 if valor_str else 0.6,
                observacoes="" if valor_str else "Sem valor detectado"
            )
            componentes.append(comp)
    
    # Sort by designator.
    def sort_key(c: Component):
        m = DESIGNADOR_PATTERN.match(c.designador)
        if m:
            return (m.group(1), int(m.group(2)))
        return (c.designador, 0)
    
    componentes.sort(key=sort_key)
    return componentes


def main():
    if len(sys.argv) < 3:
        print("Usage: python components.py <extract.json> <output.json>")
        sys.exit(1)

    in_path = Path(sys.argv[1])
    out_path = Path(sys.argv[2])

    if not in_path.exists():
        print(f"ERROR: File not found: {in_path}", file=sys.stderr)
        sys.exit(1)

    print(f"Reading extracted data: {in_path}")
    with open(in_path, 'r', encoding='utf-8') as f:
        extract_data = json.load(f)

    print("Detecting components...")
    componentes = detectar_componentes(extract_data)

    # Summary statistics
    por_tipo = defaultdict(int)
    for c in componentes:
        por_tipo[c.tipo] += 1

    print(f"Components found: {len(componentes)}")
    for tipo, count in sorted(por_tipo.items()):
        print(f"  {tipo}: {count}")

    output = {
        "arquivo_origem": extract_data.get("arquivo", ""),
        "sha256": extract_data.get("sha256"),
        "num_componentes": len(componentes),
        "componentes": [asdict(c) for c in componentes]
    }

    if "instrument_values" in extract_data:
        output["instrument_values"] = extract_data["instrument_values"]

    with open(out_path, 'w', encoding='utf-8') as f:
        json.dump(output, f, indent=2, ensure_ascii=False)

    print(f"Written to: {out_path}")


if __name__ == "__main__":
    main()