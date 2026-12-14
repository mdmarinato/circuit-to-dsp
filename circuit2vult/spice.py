#!/usr/bin/env python3
"""
Stage 5-6: SPICE Netlist Generation and Simulation
Gera netlist SPICE (.cir) a partir de componentes e redes,
e roda simulação no ngspice (DC, AC, transient).
"""

import json
import sys
import subprocess
import tempfile
import os
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass, field
from collections import defaultdict


@dataclass
class SpiceComponent:
    """Representação de um componente no netlist SPICE"""
    designador: str
    tipo_spice: str  # R, C, L, D, Q, J, X (subcircuit), V, I
    nos: List[str]   # lista de nós (nomes)
    valor: str       # valor (ex: "10k", "100n", "LM324")
    modelo: str = ""  # nome do modelo .MODEL ou .SUBCKT
    params: Dict = field(default_factory=dict)  # parâmetros extras


class NetlistGenerator:
    """Gera netlist SPICE a partir dos dados de componentes e redes"""
    
    def __init__(self, components_data: Dict, nets_data: Dict):
        self.components = {c["designador"]: c for c in components_data.get("componentes", [])}
        self.nets = {n["nome"]: n for n in nets_data.get("redes", [])}
        self.node_map = {}  # net_name -> spice_node_number
        self.gnd_node = "0"
        self.next_node = 1
        self.spice_components: List[SpiceComponent] = []
        self.model_libs = ["models/spice_models.lib"]
        self.title = "Monotron Delay - Auto-generated from PDF"
        
        # Mapeamento tipo -> prefixo SPICE
        self.tipo_prefixo = {
            'R': 'R', 'VR': 'R',      # Resistor
            'C': 'C',                 # Capacitor
            'L': 'L',                 # Indutor
            'D': 'D', 'LED': 'D',     # Diodo
            'Q': 'Q',                 # BJT
            'F': 'J',                 # JFET/MOSFET
            'IC': 'X',                # Subcircuito
            'SW': 'S',                # Chave
            'V': 'V',                 # Fonte tensão
            'I': 'I',                 # Fonte corrente
            'X': 'X',                 # Subcircuito genérico
            'JP': 'R',                # Jumper = resistor 0 ohm
            'FU': 'R',                # Fusível = resistor pequeno
            'TP': 'V',                # Test point = fonte 0V
        }
        
        # Modelos SPICE para CIs conhecidos
        self.ic_modelos = {
            'LM324': 'LM324',
            'LM358': 'LM324',  # Usa mesmo modelo
            'TL072': 'TL072',
            'TL074': 'TL072',
            '74AHC14': '74AHC14',
            '74HC14': '74AHC14',
            'PT2399': 'PT2399',
            'TPA6111': 'TPA6111A2',
            'TPS61071': 'TPS61071',
        }
        
        # Modelos para transistores/FETs
        self.transistor_modelos = {
            'IMX9': 'IMX9',
            '2SC3324': '2SC3324',
            'BC847': 'BC847',
            '2SA1037': '2SA1037',
            '2SK433': '2SK433',
            '2SK30A': 'JFET_2SK30A',
            'JFET': 'JFET_VCR',
        }
        
        # Modelos para diodos
        self.diodo_modelos = {
            '1SS355': '1SS355',
            'SCHOTTKY': 'SCHOTTKY',
            '1N4148': '1N4148',
            '1N4007': '1N4007',
        }
    
    def get_node(self, net_name: str) -> str:
        """Converte nome de rede em número de nó SPICE"""
        if net_name in self.node_map:
            return self.node_map[net_name]
        
        # Nós especiais
        upper = net_name.upper()
        if upper in ('GND', 'VSS', 'GROUND', '0'):
            self.node_map[net_name] = self.gnd_node
            return self.gnd_node
        
        # Atribui novo número
        node_num = str(self.next_node)
        self.next_node += 1
        self.node_map[net_name] = node_num
        return node_num
    
    def parse_valor_spice(self, valor: str, tipo: str) -> str:
        """Converte valor para formato SPICE"""
        if not valor:
            # Valores padrão por tipo
            defaults = {'R': '1k', 'C': '100n', 'L': '1u', 'VR': '10k'}
            return defaults.get(tipo, '1k')
        
        # Remove espaços e converte
        v = valor.strip().replace(',', '.')
        
        # Se já tem formato SPICE válido (número + sufixo opcional), usa direto
        import re
        if re.match(r'^[\d.]+[kKMGmunpf]?$', v):
            return v
        
        # Tenta extrair número de strings como "10k ohm", "100nF", etc
        match = re.match(r'^([\d.]+)\s*([kKMGmunpf]?)', v)
        if match:
            num, suf = match.groups()
            return num + suf
        
        return v
    
    def determinar_modelo(self, comp: Dict) -> Tuple[str, str]:
        """Determina modelo SPICE e tipo para o componente"""
        designador = comp["designador"]
        tipo = comp["tipo"]
        valor = comp["valor"].upper()
        
        prefixo = self.tipo_prefixo.get(tipo, 'X')
        
        # Resistores
        if tipo in ('R', 'VR', 'JP', 'FU'):
            if tipo == 'VR':
                # Potenciômero - usa subcircuito POT
                return prefixo, f"POT_{self.parse_valor_spice(comp['valor'], 'R').upper()}"
            return prefixo, ""
        
        # Capacitores
        if tipo == 'C':
            return prefixo, ""
        
        # Indutores
        if tipo == 'L':
            return prefixo, ""
        
        # Diodos
        if tipo in ('D', 'LED'):
            for key, modelo in self.diodo_modelos.items():
                if key in valor:
                    return prefixo, modelo
            return prefixo, "1N4148"  # Default
        
        # BJTs
        if tipo == 'Q':
            for key, modelo in self.transistor_modelos.items():
                if key in valor:
                    return prefixo, modelo
            return prefixo, "BC847"  # Default NPN
        
        # FETs/JFETs
        if tipo == 'F':
            for key, modelo in self.transistor_modelos.items():
                if key in valor:
                    return prefixo, modelo
            return prefixo, "JFET_VCR"  # Default JFET
        
        # CIs
        if tipo == 'IC':
            for key, modelo in self.ic_modelos.items():
                if key in valor:
                    return prefixo, modelo
            return prefixo, "LM324"  # Default
        
        return prefixo, ""
    
    def get_ic_pin_mapping(self, modelo: str, designador: str) -> Dict[int, str]:
        """Retorna mapeamento pino -> função para CIs conhecidos"""
        # Mapeamentos padrão por modelo
        mappings = {
            'LM324': {  # 14 pinos, quad op-amp
                1: 'OUT1', 2: 'IN1-', 3: 'IN1+', 4: 'VCC',
                5: 'IN2+', 6: 'IN2-', 7: 'OUT2', 8: 'OUT3',
                9: 'IN3-', 10: 'IN3+', 11: 'VEE', 12: 'IN4+',
                13: 'IN4-', 14: 'OUT4'
            },
            '74AHC14': {  # 14 pinos, hex schmitt inverter
                1: 'A1', 2: 'Y1', 3: 'A2', 4: 'Y2', 5: 'A3', 6: 'Y3',
                7: 'GND', 8: 'Y4', 9: 'A4', 10: 'Y5', 11: 'A5', 12: 'Y6',
                13: 'A6', 14: 'VCC'
            },
            'PT2399': {  # 16 pinos
                1: 'VDD', 2: 'GND', 3: 'VIN', 4: 'VOUT', 5: 'REF',
                6: 'OSC1', 7: 'OSC2', 8: 'VGG', 9: 'NC', 10: 'NC',
                11: 'NC', 12: 'NC', 13: 'NC', 14: 'NC', 15: 'NC', 16: 'NC'
            },
            'TPA6111A2': {  # 8 pinos
                1: 'SHDN', 2: 'BYPASS', 3: 'IN', 4: 'GND',
                5: 'OUT', 6: 'VDD', 7: 'NC', 8: 'NC'
            },
        }
        return mappings.get(modelo, {})
    
    def gerar_componentes_spice(self) -> List[SpiceComponent]:
        """Converte todos os componentes para formato SPICE"""
        spice_comps = []
        
        for designador, comp in self.components.items():
            tipo = comp["tipo"]
            valor = comp["valor"]
            prefixo, modelo = self.determinar_modelo(comp)
            
            # Obtém nós conectados a este componente
            pinos_conectados = []
            for net in self.nets.values():
                for pin in net.get("pinos", []):
                    if pin["designador"] == designador:
                        pinos_conectados.append({
                            'pin_num': pin.get("pin_num"),
                            'pin_nome': pin.get("pin_nome", ""),
                            'net': net["nome"]
                        })
            
            # Ordena por número do pino se disponível
            pinos_conectados.sort(key=lambda p: p['pin_num'] if p['pin_num'] is not None else 999)
            
            # Converte redes para nós SPICE
            nos_spice = [self.get_node(p['net']) for p in pinos_conectados]
            
            if not nos_spice:
                print(f"  WARNING: Skipping unconnected component {designador}")
                continue
            
            # Tratamento especial por tipo
            if tipo == 'IC' and modelo:
                # CI: usa subcircuito com pin mapping
                pin_map = self.get_ic_pin_mapping(modelo, designador)
                # Reordena nós conforme pin mapping do modelo
                nos_ordenados = []
                for pin_num in sorted(pin_map.keys()):
                    # Procura se este pino está conectado
                    encontrado = False
                    for p in pinos_conectados:
                        if p['pin_num'] == pin_num or str(p['pin_num']) == str(pin_num):
                            nos_ordenados.append(self.get_node(p['net']))
                            encontrado = True
                            break
                    if not encontrado:
                        # Pino não conectado - liga a GND ou deixa flutuando?
                        # Para pinos de alimentação, isso é erro
                        pin_name = pin_map[pin_num]
                        if pin_name in ('VCC', 'VDD', 'VEE', 'GND', 'VSS'):
                            nos_ordenados.append(self.gnd_node)
                        else:
                            nos_ordenados.append(self.gnd_node)  # ou criar nó flutuante
                
                spice_comps.append(SpiceComponent(
                    designador=designador,
                    tipo_spice='X',
                    nos=nos_ordenados,
                    valor=modelo,
                    modelo=modelo
                ))
            
            elif tipo == 'VR':
                # Potenciômetro: 3 terminais (CCW, Wiper, CW)
                # Se só tem 2 conexões, assume wiper numa extremidade
                if len(nos_spice) == 2:
                    # Adiciona nó intermediário para wiper
                    wiper_node = f"{designador}_W"
                    self.node_map[wiper_node] = wiper_node
                    # Decide qual extremidade é wiper baseado na posição
                    # Por enquanto: assume 50%
                    nos_spice = [nos_spice[0], wiper_node, nos_spice[1]]
                elif len(nos_spice) == 1:
                    # Só um terminal conectado - cria os 3
                    nos_spice = [nos_spice[0], f"{designador}_W", self.gnd_node]
                
                modelo_pot = f"POT_{self.parse_valor_spice(valor, 'R').upper()}"
                spice_comps.append(SpiceComponent(
                    designador=designador,
                    tipo_spice='X',
                    nos=nos_spice,
                    valor=modelo_pot,
                    modelo=modelo_pot
                ))
            
            elif tipo in ('Q', 'F'):
                # Transistor/FET: 3 terminais (B/E/C ou G/S/D)
                # Precisa de exatamente 3 nós
                while len(nos_spice) < 3:
                    nos_spice.append(self.gnd_node)
                nos_spice = nos_spice[:3]
                
                spice_comps.append(SpiceComponent(
                    designador=designador,
                    tipo_spice=prefixo,
                    nos=nos_spice,
                    valor=modelo if modelo else "",
                    modelo=modelo
                ))
            
            else:
                # Componentes de 2 terminais (R, C, L, D)
                while len(nos_spice) < 2:
                    nos_spice.append(self.gnd_node)
                nos_spice = nos_spice[:2]
                
                valor_spice = self.parse_valor_spice(valor, tipo)
                
                spice_comps.append(SpiceComponent(
                    designador=designador,
                    tipo_spice=prefixo,
                    nos=nos_spice,
                    valor=valor_spice,
                    modelo=modelo
                ))
        
        self.spice_components = spice_comps
        return spice_comps
    
    def gerar_netlist(self, output_path: Path, sim_commands: List[str] = None) -> str:
        """Gera o arquivo .cir completo"""
        self.gerar_componentes_spice()
        
        # Cria diretório de saída se não existir
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        lines = []
        lines.append(f"* {self.title}")
        lines.append(f"* Generated by circuit-to-vult")
        lines.append("")
        
        # Model libraries
        for lib in self.model_libs:
            lines.append(f".include {lib}")
        lines.append("")
        
        # Componentes
        for comp in self.spice_components:
            if comp.tipo_spice == 'X':
                # Subcircuito: X<name> n1 n2 ... <model>
                line = f"X{comp.designador} " + " ".join(comp.nos) + f" {comp.modelo}"
            elif comp.tipo_spice in ('Q', 'J'):
                # Transistor: Q<name> C B E <model> ou J<name> D G S <model>
                line = f"{comp.tipo_spice}{comp.designador} " + " ".join(comp.nos)
                if comp.modelo:
                    line += f" {comp.modelo}"
            else:
                # R, C, L, D, V, I: <prefix><name> n1 n2 <value> [model]
                line = f"{comp.tipo_spice}{comp.designador} " + " ".join(comp.nos) + f" {comp.valor}"
                if comp.modelo and comp.tipo_spice == 'D':
                    line += f" {comp.modelo}"
            
            lines.append(line)
        
        lines.append("")
        
        # Fontes de alimentação padrão (se não existirem)
        # Detecta redes VCC, VDD, VA, etc
        vcc_nets = [n for n in self.nets.keys() if n.upper() in ('VCC', 'VDD', 'VA', 'VCC5', '5V')]
        gnd_nets = [n for n in self.nets.keys() if n.upper() in ('GND', 'VSS', 'GROUND', '0')]
        
        for vcc in vcc_nets:
            node = self.get_node(vcc)
            if node != '0':
                lines.append(f"V_{vcc} {node} 0 DC 5")
        
        for gnd in gnd_nets:
            node = self.get_node(gnd)
            if node != '0':
                lines.append(f"V_{gnd} {node} 0 DC 0")
        
        lines.append("")
        
        # Comandos de simulação
        if sim_commands is None:
            sim_commands = [
                ".op",                    # Ponto de operação DC
                ".ac dec 20 10 100k",     # Análise AC
                ".tran 1u 10m",           # Transiente 10ms
            ]
        
        for cmd in sim_commands:
            lines.append(cmd)
        
        lines.append("")
        lines.append(".end")
        
        netlist = "\n".join(lines)
        
        with open(output_path, 'w') as f:
            f.write(netlist)
        
        return netlist


def rodar_ngspice(cir_path: Path, output_path: Path = None) -> Tuple[bool, str]:
    """Executa ngspice no netlist e retorna (sucesso, output)"""
    # Tenta encontrar ngspice no PATH ou em locais conhecidos
    ngspice_cmds = [
        "ngspice",
        "ngspice_con.exe",
        r"C:\tools\ngspice\Spice64\bin\ngspice_con.exe",
        r"C:\Program Files\ngspice\bin\ngspice_con.exe",
    ]
    
    ngspice_path = None
    for cmd in ngspice_cmds:
        try:
            result = subprocess.run([cmd, "--version"], capture_output=True, timeout=5)
            if result.returncode == 0:
                ngspice_path = cmd
                break
        except:
            continue
    
    if not ngspice_path:
        return False, "Install ngspice and add it to PATH."
    
    try:
        out_file = str(output_path) if output_path else "NUL"
        cmd = [ngspice_path, "-b", "-r", out_file, str(cir_path)]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        return result.returncode == 0, result.stdout + result.stderr
    except subprocess.TimeoutExpired:
        return False, "ngspice timeout (60s)"
    except Exception as e:
        return False, f"Could not run ngspice: {e}"


def parse_ngspice_output(output: str) -> Dict[str, Any]:
    """Parse the text output from ngspice."""
    result = {
        "dc_voltages": {},
        "ac_data": [],
        "tran_data": [],
        "errors": []
    }
    
    lines = output.split('\n')
    in_dc = False
    in_ac = False
    in_tran = False
    
    for line in lines:
        line = line.strip()
        
        if "DC OPERATING POINT" in line or "DC TRANSFER CURVES" in line:
            in_dc = True
            in_ac = in_tran = False
            continue
        if "AC ANALYSIS" in line or "FREQUENCY" in line:
            in_ac = True
            in_dc = in_tran = False
            continue
        if "TRANSIENT ANALYSIS" in line or "TIME" in line:
            in_tran = True
            in_dc = in_ac = False
            continue
        if line.startswith("---") or line.startswith("****"):
            in_dc = in_ac = in_tran = False
            continue
        
        if in_dc and line and not line.startswith("*"):
            # Tenta parsear tensões DC: "v(n1) = 2.5"
            import re
            m = re.match(r'v\((\w+)\)\s*=\s*([-\d.]+)', line)
            if m:
                result["dc_voltages"][m.group(1)] = float(m.group(2))
        
        if "error" in line.lower() or "warning" in line.lower():
            result["errors"].append(line)
    
    return result


def main():
    if len(sys.argv) < 4:
        print("Usage: python spice.py <components.json> <nets.json> <output.cir> [--sim]")
        sys.exit(1)

    comp_path = Path(sys.argv[1])
    nets_path = Path(sys.argv[2])
    out_path = Path(sys.argv[3])
    do_sim = "--sim" in sys.argv

    for p in [comp_path, nets_path]:
        if not p.exists():
            print(f"ERROR: File not found: {p}", file=sys.stderr)
            sys.exit(1)

    print(f"Reading components: {comp_path}")
    with open(comp_path, 'r', encoding='utf-8') as f:
        components_data = json.load(f)

    print(f"Reading nets: {nets_path}")
    with open(nets_path, 'r', encoding='utf-8') as f:
        nets_data = json.load(f)

    print("Generating SPICE netlist...")
    gen = NetlistGenerator(components_data, nets_data)
    netlist = gen.gerar_netlist(out_path)

    print(f"Netlist written to: {out_path}")
    print(f"  Components: {len(gen.spice_components)}")
    print(f"  Nodes: {gen.next_node - 1}")

    if do_sim:
        print("Running ngspice...")
        raw_out = out_path.with_suffix('.raw')
        success, output = rodar_ngspice(out_path, raw_out)
        
        if success:
            print("  Simulation passed")
            parsed = parse_ngspice_output(output)
            print(f"  DC voltages: {len(parsed['dc_voltages'])} nodes")
            for node, v in sorted(parsed['dc_voltages'].items()):
                print(f"    v({node}) = {v:.3f}V")
            
            # Salva resultado parseado
            result_path = out_path.with_suffix('.sim.json')
            with open(result_path, 'w') as f:
                json.dump(parsed, f, indent=2)
            print(f"  Results written to: {result_path}")
        else:
            print(f"  Simulation failed:")
            print(output[:500])


if __name__ == "__main__":
    main()