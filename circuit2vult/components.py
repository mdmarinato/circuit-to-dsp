#!/usr/bin/env python3
"""
Stage 2: Detect components
A partir do JSON bruto (textos + geometria), identifica componentes:
- Designadores (R1, C5, Q3, IC2, D1, F2, VR3...)
- Valores com unidade (10k, 100n, 2SK433, LM324...)
- Posição (bbox do texto + símbolo gráfico associado)
- Tipo inferido pela letra inicial e formato
"""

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
    valor: str             # valor bruto como string (ex: "10k", "100n", "LM324")
    unidade: str           # unidade normalizada (ohm, F, H, etc) ou "" se não aplicável
    valor_normalizado: float  # valor numérico em unidade base (ex: 10000 para 10k ohm)
    pagina: int
    bbox_texto: List[float]  # [x0, y0, x1, y1] do texto do designador
    bbox_simbolo: Optional[List[float]] = None  # bbox do símbolo gráfico associado
    pinos: List[Dict[str, Any]] = field(default_factory=list)  # para ICs: [{"num": 1, "nome": "OUT", "x": ..., "y": ...}]
    confianca: float = 1.0
    observacoes: str = ""


# Regex para designadores de componentes
# Padrão: letra(s) indicando tipo + número
DESIGNADOR_PATTERN = re.compile(r'^([A-Z]+)(\d+)$')

# Mapeamento de prefixo -> tipo canônico
TIPO_MAP = {
    'R': 'R',      # Resistor
    'VR': 'VR',    # Potenciômetro/Resistor variável
    'C': 'C',      # Capacitor
    'D': 'D',      # Diodo
    'Q': 'Q',      # Transistor BJT
    'F': 'F',      # FET/JFET/MOSFET
    'IC': 'IC',    # Circuito integrado
    'U': 'IC',     # Alternativa para CI
    'L': 'L',      # Indutor
    'T': 'L',      # Transformador (trata como indutor)
    'JP': 'JP',    # Jumper
    'J': 'JP',     # Conector
    'P': 'JP',     # Plug
    'X': 'X',      # Cristal/Oscilador
    'Y': 'X',      # Cristal
    'SW': 'SW',    # Chave
    'S': 'SW',     # Chave
    'FU': 'FU',    # Fusível
    'F': 'F',      # Fusível (ambíguo com FET - contexto decide)
    'TP': 'TP',    # Test point
    'LED': 'LED',  # LED
}

# Regex para valores com unidade
VALOR_PATTERN = re.compile(
    r'^([\d.]+)\s*([kKMGTmunp]?)([ΩFHVAs]?)$', re.IGNORECASE
)

# Sufixos de unidade para normalização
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
    """
    Converte string de valor (ex: "10k", "100n", "4.7uF") em (valor_normalizado, unidade_base).
    Retorna (0.0, "") se não conseguir parsear.
    """
    valor_str = valor_str.strip().replace(',', '.')
    
    # Tenta match com padrão numérico + sufixo + unidade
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
    
    # Valores não numéricos (modelos de componentes: LM324, 2SK433, 1SS355, etc)
    return 0.0, ""


def inferir_tipo(designador: str, valor: str) -> str:
    """Infere o tipo do componente pelo designador e valor."""
    m = DESIGNADOR_PATTERN.match(designador.upper())
    if not m:
        return 'OUTROS'
    
    prefixo = m.group(1)
    
    # Tratamento especial para VR (potenciômetro) vs V (fonte de tensão)
    if prefixo == 'VR':
        return 'VR'
    if prefixo == 'V':
        # Pode ser fonte de tensão ou varistor - olha o valor
        if any(kw in valor.upper() for kw in ['V', 'VOLT', 'DC', 'AC']):
            return 'V'  # Fonte de tensão
        return 'VR'  # Provavelmente potenciômetro
    
    # F pode ser FET ou Fusível - decide pelo valor
    if prefixo == 'F':
        if any(kw in valor.upper() for kw in ['A', 'AMP', 'FUSE', 'FUSÍVEL']):
            return 'FU'
        return 'F'  # FET/JFET/MOSFET
    
    return TIPO_MAP.get(prefixo, 'OUTROS')


def agrupar_chars_em_palavras(chars: List[Dict], max_dist_x: float = 5.0, max_dist_y: float = 3.0) -> List[Dict]:
    """
    Agrupa caracteres individuais em palavras/tokens baseado em proximidade.
    pdfplumber já faz isso com extract_words(), mas isso aqui é fallback.
    """
    if not chars:
        return []
    
    # Ordena por y (linha) depois x
    chars_sorted = sorted(chars, key=lambda c: (c['y0'], c['x0']))
    
    palavras = []
    atual = [chars_sorted[0]]
    
    for c in chars_sorted[1:]:
        ultimo = atual[-1]
        # Mesma linha? (y próximo) e x próximo
        if abs(c['y0'] - ultimo['y0']) < max_dist_y and c['x0'] - ultimo['x1'] < max_dist_x:
            atual.append(c)
        else:
            # Finaliza palavra atual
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
    
    # Última palavra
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
    """
    Encontra o valor associado a um designador: procura texto próximo (geralmente abaixo ou à direita).
    """
    dx = (designador_bbox[0] + designador_bbox[2]) / 2
    dy = (designador_bbox[1] + designador_bbox[3]) / 2
    
    candidatos = []
    for p in palavras:
        px = (p['x0'] + p['x1']) / 2
        py = (p['y0'] + p['y1']) / 2
        dist = ((px - dx) ** 2 + (py - dy) ** 2) ** 0.5
        if dist <= max_dist:
            # Heurística: valor geralmente está abaixo (y maior) ou à direita (x maior)
            # e não é outro designador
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
    """
    Tenta encontrar o símbolo gráfico associado ao designador.
    Retorna bbox do símbolo se encontrar elementos vetoriais próximos.
    """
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
    
    # Bbox que engloba todos os elementos próximos
    x0 = min(e['x0'] for e in elementos_perto)
    y0 = min(e['y0'] for e in elementos_perto)
    x1 = max(e['x1'] for e in elementos_perto)
    y1 = max(e['y1'] for e in elementos_perto)
    
    return [x0, y0, x1, y1]


def extrair_pinos_ic(designador: str, bbox_simbolo: List[float], 
                     linhas: List[Dict], palavras: List[Dict]) -> List[Dict]:
    """
    Para CIs, tenta extrair números de pinos próximos ao símbolo.
    Procura números pequenos (1, 2, 3... 14, 16, etc) nas proximidades.
    """
    if not bbox_simbolo:
        return []
    
    x0, y0, x1, y1 = bbox_simbolo
    # Área expandida ao redor do símbolo
    margin = 15
    area_x0, area_y0 = x0 - margin, y0 - margin
    area_x1, area_y1 = x1 + margin, y1 + margin
    
    pinos = []
    for p in palavras:
        px = (p['x0'] + p['x1']) / 2
        py = (p['y0'] + p['y1']) / 2
        if area_x0 <= px <= area_x1 and area_y0 <= py <= area_y1:
            texto = p['text'].strip()
            # Procura números de pino (1-2 dígitos, até ~64)
            if texto.isdigit():
                num = int(texto)
                if 1 <= num <= 64:
                    pinos.append({"num": num, "x": px, "y": py, "nome": ""})
    
    # Ordena por número do pino
    pinos.sort(key=lambda p: p['num'])
    return pinos


def detectar_componentes(extract_json: Dict[str, Any]) -> List[Component]:
    """Detect component designators, values, symbols and pins."""
    componentes = []
    designadores_vistos = set()
    
    for page_data in extract_json["paginas"]:
        page_num = page_data["page"]
        
        # Obtém palavras de texto (já agrupadas)
        palavras = page_data.get("texts_words", [])
        if not palavras:
            # Fallback: agrupa chars
            palavras = agrupar_chars_em_palavras(page_data.get("texts_chars", []))
        
        linhas = page_data.get("lines", [])
        curvas = page_data.get("curves", [])
        retangulos = page_data.get("rects", [])
        
        # Passada 1: encontra todos os designadores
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
        
        # Passada 2: para cada designador, encontra valor, símbolo, pinos
        for d in designadores_pagina:
            designador = d['designador']
            bbox_texto = d['bbox']
            
            # Valor
            valor_str = encontrar_valor_proximo(bbox_texto, palavras, prefix=d["prefixo"]) or ""
            valor_norm, unidade = parse_valor(valor_str)
            
            # Tipo
            tipo = inferir_tipo(designador, valor_str)
            
            # Símbolo gráfico associado
            bbox_simbolo = associar_simbolo(bbox_texto, linhas, curvas, retangulos)
            
            # Pinos (para ICs)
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
    
    # Ordena por designador (alfanumérico)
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

    # Salva
    output = {
        "arquivo_origem": extract_data.get("arquivo", ""),
        "num_componentes": len(componentes),
        "componentes": [asdict(c) for c in componentes]
    }

    with open(out_path, 'w', encoding='utf-8') as f:
        json.dump(output, f, indent=2, ensure_ascii=False)

    print(f"Written to: {out_path}")


if __name__ == "__main__":
    main()