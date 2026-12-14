#!/usr/bin/env python3
"""
Stage 3: Reconstruct electrical nets
A partir das linhas vetoriais do PDF, reconstrói as redes elétricas:
- Segmentos de linha que se tocam formam uma mesma rede (union-find)
- Pontos de junção (junction dots) marcam onde fios cruzados realmente se ligam
- Rótulos de rede (net labels: VCC, VA, GND, audio, cutoff, etc) ligam redes distantes
- Pinos de componentes são conectados às redes que os tocam
"""

import json
import sys
import math
from pathlib import Path
from typing import Dict, Any, List, Tuple, Set, Optional
from dataclasses import dataclass, asdict, field
from collections import defaultdict


@dataclass
class Point:
    x: float
    y: float

    def dist_to(self, other: 'Point') -> float:
        return math.hypot(self.x - other.x, self.y - other.y)

    def __eq__(self, other):
        if not isinstance(other, Point):
            return False
        return abs(self.x - other.x) < 1e-6 and abs(self.y - other.y) < 1e-6

    def __hash__(self):
        return hash((round(self.x, 3), round(self.y, 3)))


@dataclass
class WireSegment:
    """Segmento de fio reto"""
    p1: Point
    p2: Point
    page: int
    width: float = 1.0
    id: int = 0


@dataclass
class Junction:
    """Ponto de junção (bolinha no cruzamento de fios)"""
    pos: Point
    page: int
    radius: float = 2.0


@dataclass
class NetLabel:
    """Rótulo de rede (nome global como VCC, GND, audio, etc)"""
    nome: str
    pos: Point
    page: int
    bbox: List[float]  # [x0, y0, x1, y1]


@dataclass
class PinRef:
    """Referência a um pino de componente"""
    designador: str
    pin_num: Optional[int]  # None se pino não numerado (ex: resistor)
    pin_nome: str  # nome do pino se conhecido (ex: "OUT", "VCC", "1")
    pos: Point
    page: int


@dataclass
class Net:
    """Uma rede elétrica completa"""
    id: int
    nome: str  # nome da rede (pode vir de net label)
    segmentos: List[int] = field(default_factory=list)  # IDs dos wire segments
    juncoes: List[int] = field(default_factory=list)    # IDs das junctions
    pinos: List[PinRef] = field(default_factory=list)   # pinos conectados
    label: Optional[NetLabel] = None
    page: int = 1


# Tolerâncias
SNAP_TOL = 3.0       # Distância máxima para considerar dois pontos conectados
JUNCTION_TOL = 4.0   # Distância para associar junction a cruzamento
LABEL_TOL = 15.0     # Distância para associar net label a fio
PIN_TOL = 5.0        # Distância para conectar pino a fio


class UnionFind:
    """Union-Find (Disjoint Set Union) para agrupar segmentos conectados"""
    def __init__(self):
        self.parent = {}
        self.rank = {}

    def find(self, x):
        if x not in self.parent:
            self.parent[x] = x
            self.rank[x] = 0
        if self.parent[x] != x:
            self.parent[x] = self.find(self.parent[x])
        return self.parent[x]

    def union(self, x, y):
        xr, yr = self.find(x), self.find(y)
        if xr == yr:
            return
        if self.rank[xr] < self.rank[yr]:
            self.parent[xr] = yr
        elif self.rank[xr] > self.rank[yr]:
            self.parent[yr] = xr
        else:
            self.parent[yr] = xr
            self.rank[xr] += 1

    def groups(self) -> Dict[Any, List[Any]]:
        groups = defaultdict(list)
        for x in self.parent:
            groups[self.find(x)].append(x)
        return dict(groups)


def ponto_proximo(p1: Point, p2: Point, tol: float = SNAP_TOL) -> bool:
    return p1.dist_to(p2) <= tol


def segmentos_conectados(s1: WireSegment, s2: WireSegment, tol: float = SNAP_TOL) -> bool:
    """Verifica se dois segmentos se tocam nas extremidades"""
    return (ponto_proximo(s1.p1, s2.p1, tol) or
            ponto_proximo(s1.p1, s2.p2, tol) or
            ponto_proximo(s1.p2, s2.p1, tol) or
            ponto_proximo(s1.p2, s2.p2, tol))


def extrair_wire_segments(page_data: Dict) -> List[WireSegment]:
    """Converte linhas do PDF em WireSegments"""
    segments = []
    seg_id = 0
    for line in page_data.get("lines", []):
        p1 = Point(line['x0'], line['y0'])
        p2 = Point(line['x1'], line['y1'])
        # Ignora segmentos degenerados
        if p1.dist_to(p2) > 0.5:
            segments.append(WireSegment(
                p1=p1, p2=p2, page=page_data['page'],
                width=line.get('width', 1.0), id=seg_id
            ))
            seg_id += 1
    return segments


def extrair_junctions(page_data: Dict) -> List[Junction]:
    """
    Detecta pontos de junção (bolinhas nos cruzamentos).
    Procura por pequenos círculos/retângulos nos cruzamentos de linhas.
    """
    junctions = []
    # Heurística: retângulos muito pequenos (~2-4px) nos cruzamentos
    for rect in page_data.get("rects", []):
        w = abs(rect['x1'] - rect['x0'])
        h = abs(rect['y1'] - rect['y0'])
        if 1.5 <= w <= 5.0 and 1.5 <= h <= 5.0 and abs(w - h) < 2.0:
            # Parece uma bolinha de junção
            cx = (rect['x0'] + rect['x1']) / 2
            cy = (rect['y0'] + rect['y1']) / 2
            junctions.append(Junction(
                pos=Point(cx, cy),
                page=page_data['page'],
                radius=max(w, h) / 2
            ))
    return junctions


def extrair_net_labels(page_data: Dict, palavras: List[Dict]) -> List[NetLabel]:
    """
    Identifica labels de rede (textos que são nomes de redes globais).
    Nomes típicos: VCC, VDD, GND, VSS, VA, VB, audio, cutoff, resonance, pitch, etc.
    """
    NET_LABEL_PATTERNS = [
        r'^(VCC|VDD|VSS|GND|VSS|VEE|VA|VB|VC|VREF)$',
        r'^(AUDIO|IN|OUT|INPUT|OUTPUT)$',
        r'^(CUTOFF|RESONANCE|RES|FREQ|PITCH|CV|GATE)$',
        r'^(CLK|DATA|SYNC|RST|RESET|EN|ENABLE)$',
        r'^[A-Z][A-Z0-9_]{1,15}$',  # Nomes genéricos em maiúsculo com underscore
    ]
    
    import re
    patterns = [re.compile(p, re.IGNORECASE) for p in NET_LABEL_PATTERNS]
    
    labels = []
    for p in palavras:
        texto = p['text'].strip()
        for pat in patterns:
            if pat.match(texto):
                # Verifica se está perto de um fio (não é designador de componente)
                labels.append(NetLabel(
                    nome=texto.upper(),
                    pos=Point((p['x0']+p['x1'])/2, (p['y0']+p['y1'])/2),
                    page=page_data['page'],
                    bbox=[p['x0'], p['y0'], p['x1'], p['y1']]
                ))
                break
    return labels


def extrair_pinos_componentes(components_data: Dict, page_num: int) -> List[PinRef]:
    """Extrai posições dos pinos dos componentes detectados"""
    pinos = []
    for comp in components_data.get("componentes", []):
        if comp.get("pagina") != page_num:
            continue
        
        designador = comp["designador"]
        tipo = comp["tipo"]
        
        # Para ICs com pinos numerados
        for pin in comp.get("pinos", []):
            pinos.append(PinRef(
                designador=designador,
                pin_num=pin["num"],
                pin_nome=str(pin["num"]),
                pos=Point(pin["x"], pin["y"]),
                page=page_num
            ))
        
        # Para componentes de 2 terminais (R, C, D, etc) - estima posições dos terminais
        # baseando-se no bbox do símbolo
        if tipo in ('R', 'C', 'D', 'F', 'Q', 'VR', 'L') and comp.get("bbox_simbolo"):
            bbox = comp["bbox_simbolo"]
            cx = (bbox[0] + bbox[2]) / 2
            cy = (bbox[1] + bbox[3]) / 2
            w = bbox[2] - bbox[0]
            h = bbox[3] - bbox[1]
            
            # Heurística: terminais nas extremidades horizontais ou verticais
            if w > h:  # Horizontal
                pinos.append(PinRef(designador, None, "1", Point(bbox[0], cy), page_num))
                pinos.append(PinRef(designador, None, "2", Point(bbox[2], cy), page_num))
            else:  # Vertical
                pinos.append(PinRef(designador, None, "1", Point(cx, bbox[1]), page_num))
                pinos.append(PinRef(designador, None, "2", Point(cx, bbox[3]), page_num))
    
    return pinos


def agrupar_segmentos_em_redes(segments: List[WireSegment], junctions: List[Junction]) -> List[List[int]]:
    """
    Usa Union-Find para agrupar segmentos que se tocam.
    Retorna lista de grupos (cada grupo = lista de IDs de segmentos).
    """
    uf = UnionFind()
    
    # Conecta segmentos que se tocam nas extremidades
    for i, s1 in enumerate(segments):
        for j, s2 in enumerate(segments[i+1:], i+1):
            if segmentos_conectados(s1, s2):
                uf.union(s1.id, s2.id)
    
    # Junções conectam todos os segmentos que passam perto delas
    for junc in junctions:
        segs_perto = [s.id for s in segments 
                      if ponto_proximo(junc.pos, s.p1, JUNCTION_TOL) or 
                         ponto_proximo(junc.pos, s.p2, JUNCTION_TOL) or
                         # Ou se a junção está no meio do segmento
                         (min(s.p1.x, s.p2.x) - JUNCTION_TOL <= junc.pos.x <= max(s.p1.x, s.p2.x) + JUNCTION_TOL and
                          min(s.p1.y, s.p2.y) - JUNCTION_TOL <= junc.pos.y <= max(s.p1.y, s.p2.y) + JUNCTION_TOL)]
        for seg_id in segs_perto:
            uf.union(junc.pos, seg_id)  # Usa ponto da junção como chave temporária
    
    # Agrupa por raiz
    groups = uf.groups()
    
    # Filtra apenas IDs de segmentos (remove chaves de junção)
    results = []
    for root, members in groups.items():
        seg_ids = [m for m in members if isinstance(m, int)]
        if seg_ids:
            results.append(seg_ids)
    
    return results


def associar_labels_a_redes(redes: List[Net], labels: List[NetLabel], segments: List[WireSegment]) -> None:
    """Associa net labels às redes baseado na proximidade aos segmentos"""
    seg_by_id = {s.id: s for s in segments}
    
    for label in labels:
        best_net = None
        best_dist = LABEL_TOL
        
        for net in redes:
            # Distância mínima do label a qualquer segmento da rede
            for seg_id in net.segmentos:
                seg = seg_by_id.get(seg_id)
                if not seg:
                    continue
                # Distância ponto-segmento
                dist = ponto_para_segmento_dist(label.pos, seg.p1, seg.p2)
                if dist < best_dist:
                    best_dist = dist
                    best_net = net
        
        if best_net:
            if best_net.label and best_net.label.nome != label.nome:
                # Conflito: mesma rede com labels diferentes
                print(f"  WARNING: Net {best_net.id} has conflicting labels: {best_net.label.nome} vs {label.nome}")
            best_net.label = label
            best_net.nome = label.nome


def ponto_para_segmento_dist(p: Point, a: Point, b: Point) -> float:
    """Distância de um ponto a um segmento de linha"""
    # Projeção do ponto na linha
    dx, dy = b.x - a.x, b.y - a.y
    if dx == 0 and dy == 0:
        return p.dist_to(a)
    t = ((p.x - a.x) * dx + (p.y - a.y) * dy) / (dx*dx + dy*dy)
    t = max(0, min(1, t))
    proj_x = a.x + t * dx
    proj_y = a.y + t * dy
    return math.hypot(p.x - proj_x, p.y - proj_y)


def conectar_pinos_a_redes(redes: List[Net], pinos: List[PinRef], segments: List[WireSegment]) -> None:
    """Conecta pinos de componentes às redes baseado na proximidade aos segmentos"""
    seg_by_id = {s.id: s for s in segments}
    
    for pin in pinos:
        best_net = None
        best_dist = PIN_TOL
        
        for net in redes:
            for seg_id in net.segmentos:
                seg = seg_by_id.get(seg_id)
                if not seg:
                    continue
                dist = ponto_para_segmento_dist(pin.pos, seg.p1, seg.p2)
                if dist < best_dist:
                    best_dist = dist
                    best_net = net
        
        if best_net:
            best_net.pinos.append(pin)
        else:
            # Pino não conectado - cria rede nova isolada
            print(f"  WARNING: Pin {pin.designador}.{pin.pin_nome} has no net connection")


def construir_redes(extract_data: Dict, components_data: Dict) -> List[Net]:
    """Reconstruct electrical nets from geometry, labels and pins."""
    all_segments = []
    all_junctions = []
    all_labels = []
    all_pins = []
    
    # Extrai de cada página
    for page_data in extract_data["paginas"]:
        page_num = page_data["page"]
        palavras = page_data.get("texts_words", [])
        
        segments = extrair_wire_segments(page_data)
        all_segments.extend(segments)
        
        junctions = extrair_junctions(page_data)
        all_junctions.extend(junctions)
        
        labels = extrair_net_labels(page_data, palavras)
        all_labels.extend(labels)
        
        pins = extrair_pinos_componentes(components_data, page_num)
        all_pins.extend(pins)
    
    print(f"  Wire segments: {len(all_segments)}")
    print(f"  Junctions found: {len(all_junctions)}")
    print(f"  Net labels: {len(all_labels)}")
    print(f"  Component pins: {len(all_pins)}")
    
    # Agrupa segmentos em redes brutas
    grupos_segmentos = agrupar_segmentos_em_redes(all_segments, all_junctions)
    print(f"  Nets before label merging: {len(grupos_segmentos)}")
    
    # Cria objetos Net
    redes = []
    for i, seg_ids in enumerate(grupos_segmentos):
        net = Net(id=i, nome=f"NET_{i}", segmentos=seg_ids, page=1)
        redes.append(net)
    
    # Associa junções às redes
    for junc in all_junctions:
        for net in redes:
            for seg_id in net.segmentos:
                seg = next((s for s in all_segments if s.id == seg_id), None)
                if seg and (ponto_proximo(junc.pos, seg.p1, JUNCTION_TOL) or 
                           ponto_proximo(junc.pos, seg.p2, JUNCTION_TOL)):
                    net.juncoes.append(id(junc))  # Usa id do objeto como proxy
                    break
    
    # Associa labels
    associar_labels_a_redes(redes, all_labels, all_segments)
    
    # Conecta pinos
    conectar_pinos_a_redes(redes, all_pins, all_segments)
    
    # Mescla redes que têm o mesmo label (nomes globais como VCC, GND)
    redes = mesclar_redes_por_label(redes)
    
    return redes


def mesclar_redes_por_label(redes: List[Net]) -> List[Net]:
    """Mescla redes que compartilham o mesmo label global (ex: VCC em vários lugares)"""
    label_para_redes = defaultdict(list)
    sem_label = []
    
    for net in redes:
        if net.label:
            label_para_redes[net.label.nome].append(net)
        else:
            sem_label.append(net)
    
    resultado = list(sem_label)
    
    for label_nome, nets_com_label in label_para_redes.items():
        if len(nets_com_label) == 1:
            resultado.append(nets_com_label[0])
        else:
            # Mescla todas
            merged = Net(id=len(resultado), nome=label_nome, page=1)
            for net in nets_com_label:
                merged.segmentos.extend(net.segmentos)
                merged.juncoes.extend(net.juncoes)
                merged.pinos.extend(net.pinos)
            merged.label = nets_com_label[0].label
            resultado.append(merged)
            print(f"  Merged {len(nets_com_label)} nets into '{label_nome}'")
    
    return resultado


def main():
    if len(sys.argv) < 4:
        print("Usage: python nets.py <extract.json> <components.json> <output.json>")
        sys.exit(1)

    extract_path = Path(sys.argv[1])
    components_path = Path(sys.argv[2])
    out_path = Path(sys.argv[3])

    for p in [extract_path, components_path]:
        if not p.exists():
            print(f"ERROR: File not found: {p}", file=sys.stderr)
            sys.exit(1)

    print(f"Reading extracted data: {extract_path}")
    with open(extract_path, 'r', encoding='utf-8') as f:
        extract_data = json.load(f)

    print(f"Reading components: {components_path}")
    with open(components_path, 'r', encoding='utf-8') as f:
        components_data = json.load(f)

    print("Reconstructing nets...")
    redes = construir_redes(extract_data, components_data)

    # Summary statistics
    print(f"Final nets: {len(redes)}")
    for net in redes:
        num_pinos = len(net.pinos)
        label = net.label.nome if net.label else "unlabeled"
        print(f"  {net.nome}: {len(net.segmentos)} segments, {num_pinos} pins, label={label}")

    # Salva
    output = {
        "arquivo_origem": extract_data.get("arquivo", ""),
        "num_redes": len(redes),
        "redes": [
            {
                "id": net.id,
                "nome": net.nome,
                "segmentos": net.segmentos,
                "juncoes": net.juncoes,
                "pinos": [
                    {
                        "designador": p.designador,
                        "pin_num": p.pin_num,
                        "pin_nome": p.pin_nome,
                        "pos": [p.pos.x, p.pos.y],
                        "page": p.page
                    } for p in net.pinos
                ],
                "label": net.label.nome if net.label else None
            } for net in redes
        ]
    }

    with open(out_path, 'w', encoding='utf-8') as f:
        json.dump(output, f, indent=2, ensure_ascii=False)

    print(f"Written to: {out_path}")


if __name__ == "__main__":
    main()