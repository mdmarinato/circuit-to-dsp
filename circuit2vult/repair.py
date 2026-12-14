#!/usr/bin/env python3
"""
Stage 4: Repair and validate connections
Aplica regras de consistência e tenta corrigir automaticamente:
- Componente sem valor ou sem duas pontas ligadas
- Rede com um único pino
- Curto entre VCC e terra
- Contagem contra o texto do PDF
- Pinos de CI completos (alimentação)
- Rótulos coerentes (VCC, VA ligados a todos lugares)
- Teste elétrico no ngspice (integração posterior)
"""

import json
import sys
from pathlib import Path
from typing import Dict, Any, List, Set, Tuple, Optional
from dataclasses import dataclass, asdict, field
from collections import defaultdict
from enum import Enum


class Severidade(Enum):
    ERRO = "erro"
    AVISO = "aviso"
    INFO = "info"


@dataclass
class Problema:
    codigo: str
    severidade: Severidade
    mensagem: str
    componente: Optional[str] = None
    rede: Optional[str] = None
    detalhes: Dict = field(default_factory=dict)
    sugestao_reparo: Optional[str] = None


@dataclass
class RelatorioValidacao:
    problemas: List[Problema] = field(default_factory=list)
    estatisticas: Dict = field(default_factory=dict)
    
    def add(self, codigo: str, severidade: Severidade, msg: str, **kwargs):
        self.problemas.append(Problema(codigo=codigo, severidade=severidade, mensagem=msg, **kwargs))
    
    def erros(self) -> List[Problema]:
        return [p for p in self.problemas if p.severidade == Severidade.ERRO]
    
    def avisos(self) -> List[Problema]:
        return [p for p in self.problemas if p.severidade == Severidade.AVISO]


def validar_componentes(components_data: Dict, nets_data: Dict) -> RelatorioValidacao:
    """Valida componentes contra redes"""
    rel = RelatorioValidacao()
    componentes = {c["designador"]: c for c in components_data.get("componentes", [])}
    redes = {n["nome"]: n for n in nets_data.get("redes", [])}
    
    # Mapa: designador -> redes conectadas
    comp_redes = defaultdict(set)
    for net in nets_data.get("redes", []):
        for pin in net.get("pinos", []):
            comp_redes[pin["designador"]].add(net["nome"])
    
    rel.estatisticas["total_componentes"] = len(componentes)
    rel.estatisticas["componentes_com_valor"] = 0
    rel.estatisticas["componentes_sem_valor"] = 0
    rel.estatisticas["componentes_com_2_pontas"] = 0
    rel.estatisticas["componentes_com_1_ponta"] = 0
    rel.estatisticas["componentes_sem_conexao"] = 0
    
    for designador, comp in componentes.items():
        tipo = comp["tipo"]
        valor = comp["valor"]
        redes_comp = comp_redes.get(designador, set())
        
        # Verifica valor
        if valor and valor.strip():
            rel.estatisticas["componentes_com_valor"] += 1
        else:
            rel.estatisticas["componentes_sem_valor"] += 1
            rel.add(
                "COMP_SEM_VALOR", Severidade.AVISO,
                f"No value detected for component {designador} ({tipo})",
                componente=designador,
                sugestao_reparo="Inspect the extracted text near the designator"
            )
        
        # Verifica conexões (componentes de 2 terminais devem ter 2 redes distintas)
        if tipo in ('R', 'C', 'D', 'F', 'Q', 'VR', 'L'):
            if len(redes_comp) >= 2:
                rel.estatisticas["componentes_com_2_pontas"] += 1
            elif len(redes_comp) == 1:
                rel.estatisticas["componentes_com_1_ponta"] += 1
                rel.add(
                    "COMP_UMA_PONTA", Severidade.AVISO,
                    f"Component {designador} ({tipo}) has only one connection (net: {list(redes_comp)[0]})",
                    componente=designador,
                    rede=list(redes_comp)[0],
                    sugestao_reparo="Look for a wire near the other unconnected terminal"
                )
            else:
                rel.estatisticas["componentes_sem_conexao"] += 1
                rel.add(
                    "COMP_SEM_CONEXAO", Severidade.ERRO,
                    f"Component {designador} ({tipo}) has no connections",
                    componente=designador,
                    sugestao_reparo="Inspect bbox_simbolo for a missing symbol association"
                )
        
        # ICs: verifica pinos de alimentação
        if tipo == 'IC':
            pinos_conectados = set()
            for net in nets_data.get("redes", []):
                for pin in net.get("pinos", []):
                    if pin["designador"] == designador:
                        pinos_conectados.add(str(pin.get("pin_num", pin.get("pin_nome", ""))))
            
            # Pinos típicos de alimentação para CIs comuns
            pinos_alimentacao = set()
            valor_upper = valor.upper()
            if 'LM324' in valor_upper or 'LM358' in valor_upper or 'TL07' in valor_upper:
                pinos_alimentacao = {'4', '11'}  # VCC, VEE/GND para LM324 (14 pinos)
            elif '74AHC14' in valor_upper or '74HC14' in valor_upper:
                pinos_alimentacao = {'7', '14'}  # GND, VCC
            elif 'PT2399' in valor_upper:
                pinos_alimentacao = {'1', '2', '3', '4', '5', '6', '7', '8', '9', '10', '11', '12', '13', '14', '15', '16'}
            elif 'TPA6111' in valor_upper:
                pinos_alimentacao = {'1', '2', '3', '4', '5', '6', '7', '8'}  # Verificar datasheet
            elif 'TPS61071' in valor_upper:
                pinos_alimentacao = {'1', '2', '3', '4', '5', '6'}
            
            if pinos_alimentacao:
                faltando = pinos_alimentacao - pinos_conectados
                if faltando:
                    rel.add(
                        "IC_PINO_ALIMENTACAO_FALTANDO", Severidade.AVISO,
                        f"IC {designador} ({valor}) has unconnected power pins: {sorted(faltando)}",
                        componente=designador,
                        detalhes={"pinos_faltando": list(faltando), "pinos_conectados": list(pinos_conectados)},
                        sugestao_reparo="Connect the power pins to the appropriate VCC, VA or GND nets"
                    )
    
    return rel


def validar_redes(nets_data: Dict, components_data: Dict) -> RelatorioValidacao:
    """Valida redes (nets)"""
    rel = RelatorioValidacao()
    redes = nets_data.get("redes", [])
    
    rel.estatisticas["total_redes"] = len(redes)
    rel.estatisticas["redes_com_label"] = 0
    rel.estatisticas["redes_sem_label"] = 0
    rel.estatisticas["redes_1_pino"] = 0
    rel.estatisticas["redes_sem_pinos"] = 0
    
    # Detecta curto VCC-GND
    redes_por_nome = {n["nome"]: n for n in redes}
    
    vcc_nets = set()
    gnd_nets = set()
    
    for net in redes:
        nome = net["nome"].upper()
        label = (net.get("label") or "").upper()
        
        if nome.startswith("VCC") or label == "VCC" or "VCC" in label:
            vcc_nets.add(net["nome"])
        if nome.startswith("GND") or label == "GND" or "GND" in label or "VSS" in label:
            gnd_nets.add(net["nome"])
    
    # Verifica se alguma rede tem label VCC e GND simultaneamente (curto)
    for net in redes:
        label = (net.get("label") or "").upper()
        if "VCC" in label and ("GND" in label or "VSS" in label):
            rel.add(
                "CURTO_VCC_GND", Severidade.ERRO,
                f"Net {net['nome']} has a label that conflicts with VCC and GND: {label}",
                rede=net["nome"],
                sugestao_reparo="Check for junctions that incorrectly connect VCC and GND"
            )
    
    for net in redes:
        pinos = net.get("pinos", [])
        label = net.get("label")
        
        if label:
            rel.estatisticas["redes_com_label"] += 1
        else:
            rel.estatisticas["redes_sem_label"] += 1
        
        if len(pinos) == 0:
            rel.estatisticas["redes_sem_pinos"] += 1
            rel.add(
                "REDE_SEM_PINOS", Severidade.AVISO,
                f"Net {net['nome']} has no connected component pins",
                rede=net["nome"],
                sugestao_reparo="Check the geometry for a dangling wire or detached label"
            )
        elif len(pinos) == 1:
            rel.estatisticas["redes_1_pino"] += 1
            rel.add(
                "REDE_1_PINO", Severidade.AVISO,
                f"Net {net['nome']} (label: {label or 'none'}) has only one pin: {pinos[0]['designador']}.{pinos[0]['pin_nome']}",
                rede=net["nome"],
                componente=pinos[0]['designador'],
                sugestao_reparo="Look for the wire that should connect this net to another component"
            )
    
    # Verifica labels globais (VCC, GND, VA) - devem aparecer em múltiplas redes que devem ser a mesma
    labels_globais = defaultdict(list)
    for net in redes:
        if net.get("label"):
            labels_globais[net["label"]].append(net["nome"])
    
    for label, net_names in labels_globais.items():
        if len(net_names) > 1:
            # Se são redes diferentes com mesmo label, DEVEM ser mescladas
            rel.add(
                "LABEL_DUPLICADO", Severidade.ERRO,
                f"Global label '{label}' appears on {len(net_names)} separate nets: {net_names}",
                rede=",".join(net_names),
                detalhes={"label": label, "redes": net_names},
                sugestao_reparo="Merge nets that share a label"
            )
    
    return rel


def validar_contagem_pdf(extract_data: Dict, components_data: Dict) -> RelatorioValidacao:
    """Compara contagem de componentes detectados vs textos no PDF"""
    rel = RelatorioValidacao()
    
    # Extrai todos os designadores do texto do PDF
    designadores_pdf = set()
    for page in extract_data.get("paginas", []):
        for p in page.get("texts_words", []):
            texto = p["text"].strip().upper()
            if len(texto) >= 2 and texto[0].isalpha() and any(c.isdigit() for c in texto):
                # Heurística simples para designadores
                import re
                if re.match(r'^[A-Z]+[0-9]+$', texto):
                    designadores_pdf.add(texto)
    
    designadores_detectados = {c["designador"].upper() for c in components_data.get("componentes", [])}
    
    # No PDF mas não detectado
    faltando = designadores_pdf - designadores_detectados
    # Detectado mas não no PDF (pode ser ruído)
    extras = designadores_detectados - designadores_pdf
    
    rel.estatisticas["designadores_no_pdf"] = len(designadores_pdf)
    rel.estatisticas["designadores_detectados"] = len(designadores_detectados)
    rel.estatisticas["designadores_faltando"] = len(faltando)
    rel.estatisticas["designadores_extras"] = len(extras)
    
    for d in sorted(faltando):
        rel.add(
            "COMP_FALTANDO_PDF", Severidade.AVISO,
            f"Designator '{d}' appears in the PDF text without a detected component",
            componente=d,
            sugestao_reparo="Check the text grouping and symbol association"
        )
    
    for d in sorted(extras):
        rel.add(
            "COMP_EXTRA", Severidade.INFO,
            f"Detected designator '{d}' is missing from the PDF text",
            componente=d,
            sugestao_reparo="Check for OCR noise or an implicit designator"
        )
    
    return rel


def auto_reparar(nets_data: Dict, components_data: Dict, relatorio: RelatorioValidacao) -> Tuple[Dict, Dict, List[str]]:
    """
    Tenta corrigir problemas automaticamente baseado nas sugestões.
    Retorna (nets_corrigido, components_corrigido, acoes_realizadas)
    """
    import copy
    nets = copy.deepcopy(nets_data)
    components = copy.deepcopy(components_data)
    acoes = []
    
    # 1. Mescla redes com mesmo label global (LABEL_DUPLICADO)
    redes_por_label = defaultdict(list)
    for net in nets.get("redes", []):
        if net.get("label"):
            redes_por_label[net["label"]].append(net)
    
    for label, net_list in redes_por_label.items():
        if len(net_list) > 1:
            # Mescla na primeira
            base = net_list[0]
            for other in net_list[1:]:
                base["segmentos"].extend(other["segmentos"])
                base["juncoes"].extend(other["juncoes"])
                base["pinos"].extend(other["pinos"])
                # Remove a outra
                nets["redes"] = [n for n in nets["redes"] if n["id"] != other["id"]]
            acoes.append(f"Merged {len(net_list)} nets with label '{label}'")
    
    # Re-indexa IDs
    for i, net in enumerate(nets["redes"]):
        net["id"] = i
    nets["num_redes"] = len(nets["redes"])
    
    # 2. Para REDE_1_PINO: tenta encontrar fio próximo e estender (heurística simples)
    # Isso seria mais complexo - por ora apenas registra
    
    # 3. Para COMP_UMA_PONTA: tenta associar terminal solto a fio próximo
    # Requer geometria - por ora registra
    
    return nets, components, acoes


def calcular_confianca(components_data: Dict, nets_data: Dict, relatorio: RelatorioValidacao) -> Dict[str, float]:
    """Calculate confidence from component and connection checks."""
    confianca_comp = {}
    componentes = components_data.get("componentes", [])
    
    # Conta problemas por componente
    problemas_por_comp = defaultdict(list)
    for p in relatorio.problemas:
        if p.componente:
            problemas_por_comp[p.componente].append(p)
    
    for comp in componentes:
        designador = comp["designador"]
        probs = problemas_por_comp.get(designador, [])
        
        score = 1.0
        for p in probs:
            if p.severidade == Severidade.ERRO:
                score -= 0.3
            elif p.severidade == Severidade.AVISO:
                score -= 0.15
            elif p.severidade == Severidade.INFO:
                score -= 0.05
        
        # Bonus se tem valor
        if comp.get("valor"):
            score += 0.1
        
        # Bonus se tem 2 conexões
        comp_redes = set()
        for net in nets_data.get("redes", []):
            for pin in net.get("pinos", []):
                if pin["designador"] == designador:
                    comp_redes.add(net["nome"])
        if len(comp_redes) >= 2:
            score += 0.1
        
        confianca_comp[designador] = max(0.0, min(1.0, score))
    
    return confianca_comp


def main():
    if len(sys.argv) < 4:
        print("Usage: python repair.py <extract.json> <components.json> <nets.json> <output.json>")
        sys.exit(1)

    extract_path = Path(sys.argv[1])
    components_path = Path(sys.argv[2])
    nets_path = Path(sys.argv[3])
    out_path = Path(sys.argv[4])

    for p in [extract_path, components_path, nets_path]:
        if not p.exists():
            print(f"ERROR: File not found: {p}", file=sys.stderr)
            sys.exit(1)

    print(f"Reading input data...")
    with open(extract_path, 'r', encoding='utf-8') as f:
        extract_data = json.load(f)
    with open(components_path, 'r', encoding='utf-8') as f:
        components_data = json.load(f)
    with open(nets_path, 'r', encoding='utf-8') as f:
        nets_data = json.load(f)

    print("Validating...")
    rel_total = RelatorioValidacao()
    
    rel_total.problemas.extend(validar_componentes(components_data, nets_data).problemas)
    rel_total.problemas.extend(validar_redes(nets_data, components_data).problemas)
    rel_total.problemas.extend(validar_contagem_pdf(extract_data, components_data).problemas)
    
    # Agrega estatísticas
    for rel_func in [validar_componentes, validar_redes, validar_contagem_pdf]:
        rel = rel_func(extract_data if rel_func == validar_contagem_pdf else components_data, nets_data)
        for k, v in rel.estatisticas.items():
            rel_total.estatisticas[k] = rel_total.estatisticas.get(k, 0) + v

    print(f"  Errors: {len(rel_total.erros())}")
    print(f"  Warnings: {len(rel_total.avisos())}")
    print(f"  Notes: {len([p for p in rel_total.problemas if p.severidade == Severidade.INFO])}")

    print("Attempting automatic repair...")
    nets_corrigido, components_corrigido, acoes = auto_reparar(nets_data, components_data, rel_total)
    
    for acao in acoes:
        print(f"  - {acao}")

    print("Calculating confidence scores...")
    confianca = calcular_confianca(components_corrigido, nets_corrigido, rel_total)
    
    # Adiciona confiança aos componentes
    for comp in components_corrigido.get("componentes", []):
        comp["confianca"] = confianca.get(comp["designador"], 0.5)

    # Salva relatório
    report_out = out_path.with_suffix('.report.json')
    output_report = {
        "estatisticas": rel_total.estatisticas,
        "problemas": [
            {
                "codigo": p.codigo,
                "severidade": p.severidade.value,
                "mensagem": p.mensagem,
                "componente": p.componente,
                "rede": p.rede,
                "detalhes": p.detalhes,
                "sugestao_reparo": p.sugestao_reparo
            } for p in rel_total.problemas
        ],
        "confianca_por_componente": confianca,
        "acoes_reparo": acoes
    }
    
    with open(report_out, 'w', encoding='utf-8') as f:
        json.dump(output_report, f, indent=2, ensure_ascii=False)
    
    print(f"Report written to: {report_out}")

    # Salva dados corrigidos (opcional - sobrescreve ou cria novos)
    # Por enquanto salva apenas o relatório; os dados corrigidos podem ser usados pela próxima etapa
    
    # Também salva versão corrigida dos nets/components se houver mudanças
    if acoes:
        nets_fixed = out_path.parent / (out_path.stem + "_nets_fixed.json")
        comp_fixed = out_path.parent / (out_path.stem + "_comp_fixed.json")
        with open(nets_fixed, 'w', encoding='utf-8') as f:
            json.dump(nets_corrigido, f, indent=2, ensure_ascii=False)
        with open(comp_fixed, 'w', encoding='utf-8') as f:
            json.dump(components_corrigido, f, indent=2, ensure_ascii=False)
        print(f"Repaired nets: {nets_fixed}")
        print(f"Repaired components: {comp_fixed}")


if __name__ == "__main__":
    main()