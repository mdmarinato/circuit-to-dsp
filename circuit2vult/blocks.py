#!/usr/bin/env python3
"""
Identify functional circuit blocks
Divide o circuito em blocos baseados em:
- Rótulos de caixas no esquemático (VCO, LFO, VCF, DELAY, AMP, POWER)
- Conectividade (componentes que compartilham redes)
- Análise de função (osciladores, filtros, amplificadores)
"""

import json
import sys
import re
from pathlib import Path
from typing import Dict, Any, List, Set, Optional, Tuple
from dataclasses import dataclass, asdict, field
from collections import defaultdict


@dataclass
class Bloco:
    nome: str
    tipo: str  # 'VCO', 'LFO', 'VCF', 'DELAY', 'AMP', 'POWER', 'OUTROS'
    componentes: List[str] = field(default_factory=list)  # designadores
    redes_entradas: List[str] = field(default_factory=list)
    redes_saidas: List[str] = field(default_factory=list)
    redes_internas: List[str] = field(default_factory=list)
    descricao: str = ""
    confianca: float = 0.0


def detectar_labels_blocos(extract_data: Dict) -> List[Dict]:
    """
    Detecta rótulos de caixas/blocos no PDF (textos como "VCO", "LFO", "VCF", etc.)
    """
    BLOCO_KEYWORDS = [
        'VCO', 'LFO', 'VCF', 'DELAY', 'AMP', 'AMPLIFIER', 'POWER', 'PSU',
        'VOLTAGE CONTROLLED OSCILLATOR', 'LOW FREQUENCY OSCILLATOR',
        'VOLTAGE CONTROLLED FILTER', 'DELAY LINE', 'OUTPUT AMP',
        'POWER SUPPLY', 'BIAS', 'REFERENCE'
    ]
    
    labels = []
    for page in extract_data.get("paginas", []):
        for p in page.get("texts_words", []):
            texto = p["text"].strip().upper()
            for kw in BLOCO_KEYWORDS:
                if kw in texto:
                    labels.append({
                        "texto": texto,
                        "keyword": kw,
                        "page": page["page"],
                        "bbox": [p["x0"], p["y0"], p["x1"], p["y1"]],
                        "centro": [(p["x0"]+p["x1"])/2, (p["y0"]+p["y1"])/2]
                    })
                    break
    return labels


def associar_componentes_a_blocos(components_data: Dict, nets_data: Dict, 
                                   block_labels: List[Dict]) -> Dict[str, str]:
    """
    Associa cada componente a um bloco baseado em:
    1. Proximidade geométrica aos labels de bloco
    2. Conectividade (redes compartilhadas)
    3. Tipo/função do componente
    """
    componentes = {c["designador"]: c for c in components_data.get("componentes", [])}
    redes = {n["nome"]: n for n in nets_data.get("redes", [])}
    
    # Mapa rede -> componentes
    rede_para_comps = defaultdict(set)
    for net in nets_data.get("redes", []):
        for pin in net.get("pinos", []):
            rede_para_comps[net["nome"]].add(pin["designador"])
    
    # 1. Associação por proximidade geométrica aos labels
    comp_para_bloco = {}
    for label in block_labels:
        lx, ly = label["centro"]
        kw = label["keyword"]
        
        # Mapeia keyword -> tipo de bloco canônico
        tipo_bloco = {
            'VCO': 'VCO', 'VOLTAGE CONTROLLED OSCILLATOR': 'VCO',
            'LFO': 'LFO', 'LOW FREQUENCY OSCILLATOR': 'LFO',
            'VCF': 'VCF', 'VOLTAGE CONTROLLED FILTER': 'VCF',
            'DELAY': 'DELAY', 'DELAY LINE': 'DELAY',
            'AMP': 'AMP', 'AMPLIFIER': 'AMP', 'OUTPUT AMP': 'AMP',
            'POWER': 'POWER', 'PSU': 'POWER', 'POWER SUPPLY': 'POWER',
            'BIAS': 'POWER', 'REFERENCE': 'POWER'
        }.get(kw, 'OUTROS')
        
        # Encontra componentes próximos
        for designador, comp in componentes.items():
            if designador in comp_para_bloco:
                continue
            bbox = comp.get("bbox_simbolo") or comp.get("bbox_texto")
            if not bbox:
                continue
            cx = (bbox[0] + bbox[2]) / 2
            cy = (bbox[1] + bbox[3]) / 2
            dist = ((cx - lx) ** 2 + (cy - ly) ** 2) ** 0.5
            if dist < 100:  # threshold em pontos PDF
                comp_para_bloco[designador] = tipo_bloco
    
    # 2. Para componentes não associados, usa conectividade e tipo
    # Expande blocos por conectividade
    mudou = True
    while mudou:
        mudou = False
        for designador, comp in componentes.items():
            if designador in comp_para_bloco:
                continue
            
            # Olha redes deste componente
            comp_redes = set()
            for net in nets_data.get("redes", []):
                for pin in net.get("pinos", []):
                    if pin["designador"] == designador:
                        comp_redes.add(net["nome"])
            
            # Vê se compartilha redes com componentes já classificados
            votos = defaultdict(int)
            for net_name in comp_redes:
                for outro_comp in rede_para_comps.get(net_name, set()):
                    if outro_comp in comp_para_bloco:
                        votos[comp_para_bloco[outro_comp]] += 1
            
            if votos:
                melhor = max(votos, key=votos.get)
                comp_para_bloco[designador] = melhor
                mudou = True
    
    # 3. Heurística por tipo de componente para os restantes
    for designador, comp in componentes.items():
        if designador in comp_para_bloco:
            continue
        
        tipo = comp["tipo"]
        valor = comp["valor"].upper()
        
        # Regras baseadas no tipo/valor
        if 'PT2399' in valor:
            comp_para_bloco[designador] = 'DELAY'
        elif tipo == 'IC' and ('LM324' in valor or 'TL07' in valor):
            # Op-amps podem estar em vários blocos - verifica redes
            # Se conectado a VCO/VCF/Delay labels...
            pass
        elif tipo in ('Q', 'F') and '2SK433' in valor:
            comp_para_bloco[designador] = 'VCF'  # JFET no filtro
        elif tipo == 'IC' and 'TPS61071' in valor:
            comp_para_bloco[designador] = 'POWER'
        elif tipo == 'IC' and 'TPA6111' in valor:
            comp_para_bloco[designador] = 'AMP'
        elif tipo in ('R', 'C') and valor:
            # Passivos - deixa para expansão por conectividade
            pass
    
    # 4. Última passada: componentes ainda sem bloco -> OUTROS
    for designador in componentes:
        if designador not in comp_para_bloco:
            comp_para_bloco[designador] = 'OUTROS'
    
    return comp_para_bloco


def construir_blocos(comp_para_bloco: Dict[str, str], 
                     components_data: Dict, nets_data: Dict) -> List[Bloco]:
    """Constrói objetos Bloco a partir da associação"""
    
    componentes = {c["designador"]: c for c in components_data.get("componentes", [])}
    redes = {n["nome"]: n for n in nets_data.get("redes", [])}
    
    # Agrupa por bloco
    blocos_dict = defaultdict(lambda: {
        'componentes': [],
        'redes': set(),
        'tipo': ''
    })
    
    for designador, bloco_tipo in comp_para_bloco.items():
        blocos_dict[bloco_tipo]['componentes'].append(designador)
        blocos_dict[bloco_tipo]['tipo'] = bloco_tipo
        
        # Coleta redes deste componente
        for net in nets_data.get("redes", []):
            for pin in net.get("pinos", []):
                if pin["designador"] == designador:
                    blocos_dict[bloco_tipo]['redes'].add(net["nome"])
    
    # Determina entradas/saídas de cada bloco
    # Rede que conecta a componentes de OUTRO bloco = entrada/saída
    comp_para_bloco_rev = {c: b for b, data in blocos_dict.items() for c in data['componentes']}
    
    blocos_finais = []
    for bloco_nome, data in blocos_dict.items():
        redes_bloco = data['redes']
        
        entradas = []
        saidas = []
        internas = []
        
        for rede_nome in redes_bloco:
            net = redes.get(rede_nome, {})
            pinos = net.get("pinos", [])
            
            # Blocos dos componentes nesta rede
            blocos_na_rede = set()
            for pin in pinos:
                if pin["designador"] in comp_para_bloco_rev:
                    blocos_na_rede.add(comp_para_bloco_rev[pin["designador"]])
            
            if len(blocos_na_rede) > 1:
                # Rede compartilhada - é interface
                if bloco_nome in ['VCO', 'LFO'] and 'VCF' in blocos_na_rede:
                    saidas.append(rede_nome)
                elif bloco_nome in ['VCF', 'DELAY'] and 'AMP' in blocos_na_rede:
                    saidas.append(rede_nome)
                elif bloco_nome in ['AMP'] and 'POWER' in blocos_na_rede:
                    pass  # alimentação
                else:
                    entradas.append(rede_nome)
            else:
                internas.append(rede_nome)
        
        # Descrição por tipo
        descricoes = {
            'VCO': 'Voltage Controlled Oscillator - Sawtooth/Pulse, 1V/oct',
            'LFO': 'Low Frequency Oscillator - Triangle/Square, rate control',
            'VCF': 'Voltage Controlled Filter - 2-pole MS-20 style, resonance',
            'DELAY': 'PT2399 Delay Line with feedback and RC filters',
            'AMP': 'Output Amplifier (TPA6111A2) with volume control',
            'POWER': 'Power Supply (TPS61071 boost + bias reference)',
            'OUTROS': 'Componentes não classificados'
        }
        
        bloco = Bloco(
            nome=bloco_nome,
            tipo=bloco_nome,
            componentes=sorted(data['componentes']),
            redes_entradas=entradas,
            redes_saidas=saidas,
            redes_internas=internas,
            descricao=descricoes.get(bloco_nome, ''),
            confianca=0.8 if bloco_nome != 'OUTROS' else 0.3
        )
        blocos_finais.append(bloco)
    
    # Ordena por tipo canônico
    ordem = ['VCO', 'LFO', 'VCF', 'DELAY', 'AMP', 'POWER', 'OUTROS']
    blocos_finais.sort(key=lambda b: ordem.index(b.tipo) if b.tipo in ordem else 99)
    
    return blocos_finais


def exportar_subcircuitos_por_bloco(blocos: List[Bloco], 
                                     components_data: Dict, nets_data: Dict,
                                     output_dir: Path) -> Dict[str, Any]:
    """Export a separate SPICE netlist for each block."""
    
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Importa gerador SPICE
    sys.path.insert(0, str(Path(__file__).parent))
    from spice import NetlistGenerator
    
    resultados = {}
    
    for bloco in blocos:
        if bloco.tipo == 'OUTROS':
            continue
        
        # Filtra componentes e redes do bloco
        comps_bloco = {c["designador"]: c for c in components_data.get("componentes", []) 
                       if c["designador"] in bloco.componentes}
        
        # Redes que têm pelo menos um pino neste bloco
        redes_bloco = {}
        for net in nets_data.get("redes", []):
            pinos_bloco = [p for p in net.get("pinos", []) 
                          if p["designador"] in bloco.componentes]
            if pinos_bloco:
                net_copy = dict(net)
                net_copy["pinos"] = pinos_bloco
                redes_bloco[net["nome"]] = net_copy
        
        # Dados filtrados
        comp_data = {"componentes": list(comps_bloco.values())}
        nets_data_filtrado = {"redes": list(redes_bloco.values())}
        
        # Gera netlist
        cir_path = output_dir / f"{bloco.nome.lower()}.cir"
        gen = NetlistGenerator(comp_data, nets_data_filtrado)
        netlist = gen.gerar_netlist(cir_path)
        
        resultados[bloco.nome] = {
            "cir_path": str(cir_path),
            "componentes": bloco.componentes,
            "redes_entradas": bloco.redes_entradas,
            "redes_saidas": bloco.redes_saidas,
            "netlist": netlist
        }
        
        print(f"  Block {bloco.nome}: {len(bloco.componentes)} components -> {cir_path}")
    
    return resultados


def main():
    if len(sys.argv) < 5:
        print("Usage: python blocks.py <extract.json> <components.json> <nets.json> <output.json> [--export-dir DIR]")
        sys.exit(1)

    extract_path = Path(sys.argv[1])
    comp_path = Path(sys.argv[2])
    nets_path = Path(sys.argv[3])
    out_path = Path(sys.argv[4])
    
    export_dir = None
    if "--export-dir" in sys.argv:
        idx = sys.argv.index("--export-dir")
        if idx + 1 < len(sys.argv):
            export_dir = Path(sys.argv[idx + 1])

    for p in [extract_path, comp_path, nets_path]:
        if not p.exists():
            print(f"ERROR: File not found: {p}", file=sys.stderr)
            sys.exit(1)

    print(f"Reading input data...")
    with open(extract_path, 'r', encoding='utf-8') as f:
        extract_data = json.load(f)
    with open(comp_path, 'r', encoding='utf-8') as f:
        components_data = json.load(f)
    with open(nets_path, 'r', encoding='utf-8') as f:
        nets_data = json.load(f)

    print("Detecting block labels in the PDF...")
    block_labels = detectar_labels_blocos(extract_data)
    print(f"  Labels found: {[l['keyword'] for l in block_labels]}")

    print("Assigning components to blocks...")
    comp_para_bloco = associar_componentes_a_blocos(components_data, nets_data, block_labels)

    print("Building blocks...")
    blocos = construir_blocos(comp_para_bloco, components_data, nets_data)

    print(f"Blocks identified: {len(blocos)}")
    for bloco in blocos:
        print(f"  {bloco.nome} ({bloco.tipo}): {len(bloco.componentes)} comps, "
              f"inputs={len(bloco.redes_entradas)}, outputs={len(bloco.redes_saidas)}, "
              f"conf={bloco.confianca:.1f}")

    # Exporta subcircuitos se pedido
    if export_dir:
        print(f"Exporting subcircuits to {export_dir}...")
        exportar_subcircuitos_por_bloco(blocos, components_data, nets_data, export_dir)

    # Salva resultado
    output = {
        "blocos": [asdict(b) for b in blocos],
        "comp_para_bloco": comp_para_bloco,
        "labels_detectados": block_labels
    }

    with open(out_path, 'w', encoding='utf-8') as f:
        json.dump(output, f, indent=2, ensure_ascii=False)

    print(f"Written to: {out_path}")


if __name__ == "__main__":
    main()