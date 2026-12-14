#!/usr/bin/env python3
"""
Vult Generator - Main Entry Point
==================================
Generate Vult code for identified circuit blocks.
Combina:
- Linear circuits (MNA + trapezoidal)
- Non-linear models (JFET, diodes, saturation)
- Behavioral templates (PT2399, VCO, LFO)

Gera arquivos .vult por bloco e um arquivo principal.
"""

import json
import sys
from pathlib import Path
from typing import Dict, List, Any, Optional
from dataclasses import dataclass

# Imports dos submódulos
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from linear import LinearCircuitToVult
from nonlinear import NonLinearModels
from templates import BehavioralTemplates, generate_all_templates


@dataclass
class BlockVultSpec:
    """Especificação para geração Vult de um bloco"""
    name: str
    tipo: str  # 'VCO', 'LFO', 'VCF', 'DELAY', 'AMP', 'POWER', 'LINEAR', 'OUTROS'
    componentes: List[str]
    redes_entradas: List[str]
    redes_saidas: List[str]
    redes_internas: List[str] = None
    descricao: str = ""
    template_usar: str = ""  # nome do template se aplicável
    confianca: float = 0.0
    
    def __post_init__(self):
        if self.redes_internas is None:
            self.redes_internas = []


class VultGenerator:
    """Gerador principal de código Vult"""
    
    def __init__(self, sample_rate: float = 48000.0, output_dir: Path = None):
        self.sample_rate = sample_rate
        self.output_dir = output_dir or Path("build/vult")
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        self.linear_conv = LinearCircuitToVult(sample_rate)
        self.nonlinear = NonLinearModels()
        self.templates = BehavioralTemplates()
        
        # Mapeia tipo de bloco -> estratégia
        self.block_strategies = {
            'VCO': 'template',
            'LFO': 'template',
            'VCF': 'template',  # ou hybrid: linear + JFET não-linear
            'DELAY': 'template',
            'AMP': 'template',
            'POWER': 'template',
            'LINEAR': 'mna',
            'OUTROS': 'skip',
        }
    
    def determine_strategy(self, block_spec: BlockVultSpec) -> str:
        """Determina estratégia de geração para o bloco"""
        return self.block_strategies.get(block_spec.tipo, 'skip')
    
    def generate_block(self, block_spec: BlockVultSpec, 
                       components_data: Dict, nets_data: Dict) -> str:
        """Gera código Vult para um bloco específico"""
        strategy = self.determine_strategy(block_spec)
        
        if strategy == 'template':
            return self._generate_from_template(block_spec)
        elif strategy == 'mna':
            return self._generate_from_mna(block_spec, components_data, nets_data)
        else:
            return f"// Block {block_spec.name} ({block_spec.tipo}): generation strategy unavailable\n"
    
    def _generate_from_template(self, block_spec: BlockVultSpec) -> str:
        """Gera usando template comportamental"""
        templates_map = {
            'VCO': self.templates.vco_1v_oct,
            'LFO': self.templates.lfo_triangle_square,
            'VCF': self.templates.vcf_ms20_style,
            'DELAY': self.templates.pt2399_delay,
            'AMP': self.templates.tpa6111_amp,
            'POWER': self.templates.bias_reference,
        }
        
        template_func = templates_map.get(block_spec.tipo)
        if template_func:
            instance_name = block_spec.name.lower()
            code = template_func(instance_name)
            
            # Adiciona metadados
            header = f"// Block: {block_spec.name} ({block_spec.tipo})\n"
            header += f"// Components: {', '.join(block_spec.componentes)}\n"
            header += f"// Inputs: {', '.join(block_spec.redes_entradas)}\n"
            header += f"// Outputs: {', '.join(block_spec.redes_saidas)}\n"
            header += f"// Confidence: {block_spec.confianca:.1f}\n"
            
            return header + code
        else:
            return f"// Template unavailable for {block_spec.tipo}\n"
    
    def _generate_from_mna(self, block_spec: BlockVultSpec,
                           components_data: Dict, nets_data: Dict) -> str:
        """Gera usando análise nodal modificada (para circuitos lineares puros)"""
        # TODO: Implementar extração do subcircuito e MNA
        return f"// MNA generation for {block_spec.name} - NOT YET IMPLEMENTED\n"
    
    def generate_all(self, blocks_data: Dict, components_data: Dict, 
                     nets_data: Dict) -> Dict[str, str]:
        """Gera código Vult para todos os blocos"""
        resultados = {}
        
        # Gera library de modelos não-lineares
        nonlinear_lib = self.nonlinear.generate_all()
        resultados["nonlinear_models.vult"] = nonlinear_lib
        
        # Gera templates library
        templates_lib = generate_all_templates()
        resultados["templates.vult"] = templates_lib
        
        # Gera cada bloco
        block_codes = {}
        for bloco_dict in blocks_data.get("blocos", []):
            # Read the existing block JSON fields.
            block_spec = BlockVultSpec(
                name=bloco_dict.get("nome", ""),
                tipo=bloco_dict.get("tipo", ""),
                componentes=bloco_dict.get("componentes", []),
                redes_entradas=bloco_dict.get("redes_entradas", []),
                redes_saidas=bloco_dict.get("redes_saidas", []),
                redes_internas=bloco_dict.get("redes_internas", []),
                descricao=bloco_dict.get("descricao", ""),
                confianca=bloco_dict.get("confianca", 0.0)
            )
            
            if block_spec.tipo == 'OUTROS':
                continue
            
            vult_code = self.generate_block(block_spec, components_data, nets_data)
            
            filename = f"{block_spec.name.lower()}.vult"
            resultados[filename] = vult_code
            block_codes[block_spec.name] = vult_code
            
            # Salva arquivo individual
            out_path = self.output_dir / filename
            with open(out_path, 'w', encoding='utf-8') as f:
                f.write(vult_code)
        
        # Gera arquivo principal (top-level) - SINGLE FILE with all code
        main_code = self._generate_main(blocks_data, nonlinear_lib, templates_lib, block_codes)
        resultados["monotron_delay.vult"] = main_code
        
        main_path = self.output_dir / "monotron_delay.vult"
        with open(main_path, 'w', encoding='utf-8') as f:
            f.write(main_code)
        
        return resultados
    
    def _generate_main(self, blocks_data: Dict, nonlinear_lib: str, 
                       templates_lib: str, block_codes: Dict) -> str:
        """Gera arquivo principal que combina todo o código (sem #include - Vult não suporta)"""
        lines = [
            "// ============================================================",
            "// MONOTRON DELAY - Main Vult File",
            "// Auto-generated by circuit-to-vult",
            "// ============================================================",
            "",
        ]
        
        # Adiciona modelos não-lineares
        lines.append("// ============================================================")
        lines.append("// NONLINEAR MODELS")
        lines.append("// ============================================================")
        lines.append("")
        lines.append(nonlinear_lib)
        lines.append("")
        
        # Adiciona templates
        lines.append("// ============================================================")
        lines.append("// BEHAVIORAL TEMPLATES")
        lines.append("// ============================================================")
        lines.append("")
        lines.append(templates_lib)
        lines.append("")
        
        # Adiciona cada bloco
        for bloco_dict in blocks_data.get("blocos", []):
            nome = bloco_dict["nome"]
            if bloco_dict["tipo"] != 'OUTROS' and nome in block_codes:
                lines.append(f"// ============================================================")
                lines.append(f"// BLOCK: {nome}")
                lines.append(f"// ============================================================")
                lines.append("")
                lines.append(block_codes[nome])
                lines.append("")
        
        lines.append("// ============================================================")
        lines.append("// TOP-LEVEL")
        lines.append("// ============================================================")
        lines.append("")
        
        # Usa apenas a função top-level do template (sem repetir templates)
        top_level_only = self.templates.monotron_delay_complete().split("// ============================================================")[-1].split("// TOP-LEVEL INSTRUMENT")[-1].strip()
        lines.append("// TOP-LEVEL INSTRUMENT")
        lines.append(top_level_only)
        
        return "\n".join(lines)


def load_json(path: Path) -> Dict:
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)


def main():
    if len(sys.argv) < 4:
        print("Usage: python generator.py <blocks.json> <components.json> <nets.json> [--out-dir DIR] [--sr RATE]")
        sys.exit(1)

    blocks_path = Path(sys.argv[1])
    comp_path = Path(sys.argv[2])
    nets_path = Path(sys.argv[3])
    
    output_dir = Path("build/vult")
    sample_rate = 48000.0
    
    if "--out-dir" in sys.argv:
        idx = sys.argv.index("--out-dir")
        output_dir = Path(sys.argv[idx + 1])
    
    if "--sr" in sys.argv:
        idx = sys.argv.index("--sr")
        sample_rate = float(sys.argv[idx + 1])

    for p in [blocks_path, comp_path, nets_path]:
        if not p.exists():
            print(f"ERROR: File not found: {p}", file=sys.stderr)
            sys.exit(1)

    print(f"Reading input data...")
    blocks_data = load_json(blocks_path)
    components_data = load_json(comp_path)
    nets_data = load_json(nets_path)

    print(f"Writing Vult code to {output_dir}...")
    gen = VultGenerator(sample_rate, output_dir)
    resultados = gen.generate_all(blocks_data, components_data, nets_data)

    print(f"Files generated: {len(resultados)}")
    for fname in resultados:
        print(f"  {fname}")

    print(f"\nMain output: {output_dir}/monotron_delay.vult")


if __name__ == "__main__":
    main()