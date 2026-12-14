#!/usr/bin/env python3
"""
Non-Linear Models for Vult
==========================
Modelos simplificados para elementos não-lineares:
- JFET como resistor controlado por tensão (VCR)
- Diodos com modelo exponencial simplificado (tanh)
- Saturação de op-amps
- Clipping suave/duro

Calibrados contra simulação SPICE.
"""

from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass


@dataclass
class JFET_VCR_Model:
    """
    JFET como Voltage-Controlled Resistor (VCR)
    
    Modelo baseado na região ôhmica (triodo) do JFET:
    Id = beta * (2*(Vgs - Vth)*Vds - Vds^2)  para Vds < Vgs - Vth
    
    Resistência efetiva: Rds_on = 1 / (beta * (Vgs - Vth))  para Vds pequeno
    
    Para Vult, usamos aproximação:
    R = R_min + (R_max - R_min) / (1 + exp(k * (Vctrl - Vth)))
    
    Ou modelo mais simples tipo "tanh":
    g = gm * tanh(Vctrl / Vscale)
    """
    
    # Parâmetros do 2SK433 típico
    Vth: float = -1.8      # Vgs(off) threshold voltage
    Beta: float = 5.5e-3   # Transcondutância parameter (A/V^2)
    R_min: float = 100     # Resistência mínima (ohms) - Vgs = 0
    R_max: float = 1e6     # Resistência máxima (ohms) - Vgs << Vth
    Vctrl_scale: float = 1.0  # Escala da tensão de controle
    
    def resistance(self, vgs: float) -> float:
        """Resistência dreno-fonte em função de Vgs"""
        # Região de corte
        if vgs <= self.Vth:
            return self.R_max
        
        # Região ôhmica (pequeno Vds)
        # gm = Beta * (Vgs - Vth)
        # Rds = 1/gm
        gm = self.Beta * (vgs - self.Vth)
        rds = 1.0 / max(gm, 1e-6)
        
        # Limita
        return max(self.R_min, min(self.R_max, rds))
    
    def current(self, vgs: float, vds: float) -> float:
        """Corrente de dreno (modelo completo)"""
        if vgs <= self.Vth:
            return 0.0
        
        vgs_th = vgs - self.Vth
        
        if vds >= vgs_th:
            # Saturação
            return 0.5 * self.Beta * vgs_th * vgs_th * (1 + 0.01 * vds)  # lambda = 0.01
        else:
            # Triodo/ôhmica
            return self.Beta * (2 * vgs_th * vds - vds * vds)


@dataclass 
class DiodeModel:
    """
    Diodo com modelo exponencial simplificado
    
    Shockley: I = Is * (exp(V/(n*Vt)) - 1)
    
    Para Vult, usamos aproximação tanh:
    I = Is * 2 * sinh(V/(2*n*Vt)) ≈ Is * tanh(V/(n*Vt)) * exp(|V|/(2*n*Vt))
    
    Ou modelo piecewise-linear suave:
    """
    Is: float = 1e-9       # Corrente de saturação
    N: float = 1.05        # Fator de idealidade
    Vt: float = 0.02585    # Tensão térmica a 25°C
    Rs: float = 0.5        # Resistência série
    Cjo: float = 2e-12     # Capacitância junção (opcional)
    
    def current(self, v: float) -> float:
        """Corrente do diodo"""
        # Modelo exponencial exato
        return self.Is * (pow(2.718281828, v / (self.N * self.Vt)) - 1)
    
    def current_tanh(self, v: float) -> float:
        """Aproximação tanh para Vult (mais eficiente)"""
        # I ≈ 2*Is*sinh(V/(2*n*Vt)) 
        # Para V >> n*Vt: I ≈ Is*exp(V/(n*Vt))
        # Para V << -n*Vt: I ≈ -Is
        x = v / (2 * self.N * self.Vt)
        # tanh approximation: sinh(x) ≈ x para x pequeno, ≈ sign(x)*exp(|x|)/2 para x grande
        # Usamos: 2*sinh(x) = (exp(x) - exp(-x)) ≈ tanh(x) * exp(|x|) 
        # Melhor: I = Is * (tanh(V/(2*n*Vt)) * exp(|V|/(2*n*Vt)) * 2) ... complicado
        # Vamos usar aproximação prática:
        v_scaled = v / (self.N * self.Vt)
        return self.Is * (pow(2.718281828, max(-20, min(20, v_scaled))) - 1)
    
    def conductance(self, v: float) -> float:
        """Condutância dinâmica dI/dV"""
        return self.Is / (self.N * self.Vt) * pow(2.718281828, v / (self.N * self.Vt))


@dataclass
class OpAmpSaturation:
    """
    Saturação de amplificador operacional
    
    Modelo: Vout = gain * (V+ - V-) limitado aos rails
    Com transição suave (tanh) near rails
    """
    gain: float = 100000      # Ganho em malha aberta
    vcc: float = 5.0          # Rail positivo
    vee: float = 0.0          # Rail negativo (GND)
    slew_rate: float = 0.5e6  # V/s
    
    def output(self, vdiff: float, vprev: float, dt: float) -> float:
        """Saída com saturação e slew rate limiting"""
        # Ideal
        v_ideal = self.gain * vdiff
        
        # Slew rate limiting
        max_change = self.slew_rate * dt
        if v_ideal > vprev + max_change:
            v_ideal = vprev + max_change
        elif v_ideal < vprev - max_change:
            v_ideal = vprev - max_change
        
        # Saturação suave com tanh
        # Transição suave ~0.5V antes dos rails
        headroom = 0.5
        v_sat = self.vee + headroom + (self.vcc - self.vee - 2*headroom) * \
                (0.5 + 0.5 * ((v_ideal - (self.vee + headroom)) / 
                              max(0.1, (self.vcc - self.vee - 2*headroom))))
        
        # Hard clamp final
        return max(self.vee, min(self.vcc, v_sat))


@dataclass
class SoftClipper:
    """
    Soft clipper baseado em tanh - típico de distorção analógica
    
    y = drive * tanh(x / drive)
    """
    drive: float = 1.0
    symmetry: float = 0.0  # -1 a 1, assimetria (even harmonics)
    
    def process(self, x: float) -> float:
        # Assimetria: adiciona termo even-order
        x_asym = x * (1 + self.symmetry * 0.1 * x)
        return self.drive * (pow(2.718281828, x_asym/self.drive) - pow(2.718281828, -x_asym/self.drive)) / \
               (pow(2.718281828, x_asym/self.drive) + pow(2.718281828, -x_asym/self.drive))
    
    def process_tanh(self, x: float) -> float:
        """Versão direta com tanh (Vult tem tanh nativo)"""
        return self.drive * math.tanh(x / self.drive)


import math


class NonLinearModels:
    """Container para todos os modelos não-lineares"""
    
    def __init__(self):
        self.jfet_vcr = JFET_VCR_Model()
        self.diode_1ss355 = DiodeModel(Is=1e-9, N=1.05, Rs=0.5, Cjo=2e-12)
        self.diode_schottky = DiodeModel(Is=1e-9, N=1.05, Rs=0.3, Cjo=1e-12)
        self.opamp_sat = OpAmpSaturation()
        self.soft_clip = SoftClipper()
    
    def generate_jfet_vcr_vult(self, instance_name: str = "jfet_vcr") -> str:
        """Gera código Vult para JFET VCR"""
        return f'''// JFET Voltage-Controlled Resistor (2SK433 model)
fun {instance_name}_do(vgs:real, vds:real) : real {{
  mem Vth = -1.8;
  mem Beta = 0.0055;
  
  if (vgs <= Vth) {{
    return 0.0;
  }} else {{
    mem vgs_th = vgs - Vth;
    if (vds >= vgs_th) {{
      // Saturation
      return 0.5 * Beta * vgs_th * vgs_th * (1.0 + 0.01 * vds);
    }} else {{
      // Triodo
      return Beta * (2.0 * vgs_th * vds - vds * vds);
    }}
  }}
}}'''

    def generate_diode_vult(self, instance_name: str = "diode", model: str = "1SS355") -> str:
        """Gera código Vult para diodo"""
        if model == "1SS355":
            Is, N, Rs = 1e-9, 1.05, 0.5
        elif model == "SCHOTTKY":
            Is, N, Rs = 1e-9, 1.05, 0.3
        else:
            Is, N, Rs = 1e-12, 1.0, 0.0  # 1N4148 genérico
        
        return f'''// Diode {model} model
fun {instance_name}_do(v:real) : real {{
  mem Is = {Is:.2e};
  mem N = {N};
  mem Vt = 0.02585;
  mem Rs = {Rs};
  
  // Modelo exponencial com Rs
  // I = Is * (exp((V - I*Rs)/(N*Vt)) - 1)
  // Approximate with one Newton iteration.
  mem i_est = Is * (pow(2.718281828, v / (N * Vt)) - 1.0);
  mem v_drop = i_est * Rs;
  return Is * (pow(2.718281828, (v - v_drop) / (N * Vt)) - 1.0);
}}'''

    def generate_opamp_sat_vult(self, instance_name: str = "opamp_sat") -> str:
        """Gera código Vult para op-amp com saturação"""
        return f'''// Op-amp with saturation and slew rate limiting
fun {instance_name}_do(vdiff:real) : real {{
  mem vout_prev = 0.0;
  
  mem gain = 100000.0;
  mem vcc = 5.0;
  mem vee = 0.0;
  mem sr = 500000.0;  // V/s
  mem dt = 1.0/48000.0;
  
  mem v_ideal = gain * vdiff;
  
  // Slew rate
  mem max_chg = sr * dt;
  if (v_ideal > vout_prev + max_chg) {{
    v_ideal = vout_prev + max_chg;
  }} else if (v_ideal < vout_prev - max_chg) {{
    v_ideal = vout_prev - max_chg;
  }}
  
  // Soft saturation (tanh)
  mem headroom = 0.5;
  mem range = vcc - vee - 2.0*headroom;
  mem center = vee + headroom + range/2.0;
  mem vout = center + range/2.0 * tanh((v_ideal - center) / (range/4.0));
  
  // Hard clamp
  if (vout < vee) {{
    vout = vee;
  }} else if (vout > vcc) {{
    vout = vcc;
  }}
  
  vout_prev = vout;
  return vout;
}}'''

    def generate_soft_clipper_vult(self, instance_name: str = "softclip") -> str:
        """Gera código Vult para soft clipper"""
        return f'''// Soft clipper (tanh-based distortion)
fun {instance_name}_do(x:real, drive:real) : real {{
  return drive * tanh(x / drive);
}}'''

    def generate_all(self) -> str:
        """Gera todos os modelos como library Vult"""
        parts = [
            "// Non-linear Models Library for Monotron Delay",
            "// Auto-generated by circuit-to-vult",
            "",
            self.generate_jfet_vcr_vult("jfet_2sk433"),
            "",
            self.generate_diode_vult("diode_1ss355", "1SS355"),
            "",
            self.generate_diode_vult("diode_schottky", "SCHOTTKY"),
            "",
            self.generate_opamp_sat_vult("opamp_lm324"),
            "",
            self.generate_soft_clipper_vult("softclip"),
            "",
        ]
        return "\n".join(parts)


if __name__ == "__main__":
    models = NonLinearModels()
    print(models.generate_all())