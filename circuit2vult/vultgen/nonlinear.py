#!/usr/bin/env python3
"""Simplified JFET, diode, op-amp and clipping models."""

from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass


@dataclass
class JFET_VCR_Model:
    """Model a JFET as a voltage-controlled resistor at small drain-source voltages."""
    
    # Typical 2SK433 parameters
    Vth: float = -1.8      # Vgs(off) threshold voltage
    Beta: float = 5.5e-3   # Transconductance parameter in A/V²
    R_min: float = 100     # Minimum resistance in ohms at zero gate bias
    R_max: float = 1e6     # Maximum resistance in ohms below cutoff
    Vctrl_scale: float = 1.0  # Control voltage scale
    
    def resistance(self, vgs: float) -> float:
        """Compute drain-source resistance as a function of gate bias."""
        # Cutoff
        if vgs <= self.Vth:
            return self.R_max
        
        # Ohmic region at low drain-source voltage
        # gm = Beta * (Vgs - Vth)
        # Rds = 1/gm
        gm = self.Beta * (vgs - self.Vth)
        rds = 1.0 / max(gm, 1e-6)
        
        # Clamp the resistance.
        return max(self.R_min, min(self.R_max, rds))
    
    def current(self, vgs: float, vds: float) -> float:
        """Calculate the drain current."""
        if vgs <= self.Vth:
            return 0.0
        
        vgs_th = vgs - self.Vth
        
        if vds >= vgs_th:
            # Saturation
            return 0.5 * self.Beta * vgs_th * vgs_th * (1 + 0.01 * vds)  # lambda = 0.01
        else:
            # Triode region
            return self.Beta * (2 * vgs_th * vds - vds * vds)


@dataclass 
class DiodeModel:
    """Approximate diode behavior with the Shockley equation."""
    Is: float = 1e-9       # Saturation current
    N: float = 1.05        # Ideality factor
    Vt: float = 0.02585    # Thermal voltage at 25 °C
    Rs: float = 0.5        # Series resistance
    Cjo: float = 2e-12     # Optional junction capacitance
    
    def current(self, v: float) -> float:
        """Calculate diode current."""
        return self.Is * (pow(2.718281828, v / (self.N * self.Vt)) - 1)
    
    def current_tanh(self, v: float) -> float:
        """Approximate diode current with a bounded exponent."""
        x = v / (2 * self.N * self.Vt)
        v_scaled = v / (self.N * self.Vt)
        return self.Is * (pow(2.718281828, max(-20, min(20, v_scaled))) - 1)
    
    def conductance(self, v: float) -> float:
        """Return the differential conductance dI/dV."""
        return self.Is / (self.N * self.Vt) * pow(2.718281828, v / (self.N * self.Vt))


@dataclass
class OpAmpSaturation:
    """Model op-amp saturation and slew rate."""
    gain: float = 100000      # Open-loop gain
    vcc: float = 5.0          # Positive rail
    vee: float = 0.0          # Negative rail at ground
    slew_rate: float = 0.5e6  # V/s
    
    def output(self, vdiff: float, vprev: float, dt: float) -> float:
        """Apply slew-rate limiting and saturation."""
        # Ideal
        v_ideal = self.gain * vdiff
        
        # Slew rate limiting
        max_change = self.slew_rate * dt
        if v_ideal > vprev + max_change:
            v_ideal = vprev + max_change
        elif v_ideal < vprev - max_change:
            v_ideal = vprev - max_change
        
        # Smooth saturation using tanh.
        # Begin the transition about 0.5 V before the rails.
        headroom = 0.5
        v_sat = self.vee + headroom + (self.vcc - self.vee - 2*headroom) * \
                (0.5 + 0.5 * ((v_ideal - (self.vee + headroom)) / 
                              max(0.1, (self.vcc - self.vee - 2*headroom))))
        
        # Hard clamp final
        return max(self.vee, min(self.vcc, v_sat))


@dataclass
class SoftClipper:
    """Soft clipping with a hyperbolic tangent."""
    drive: float = 1.0
    symmetry: float = 0.0  # Asymmetry from -1 to 1 controls even harmonics.
    
    def process(self, x: float) -> float:
        # Introduce an even-order term.
        x_asym = x * (1 + self.symmetry * 0.1 * x)
        return self.drive * (pow(2.718281828, x_asym/self.drive) - pow(2.718281828, -x_asym/self.drive)) / \
               (pow(2.718281828, x_asym/self.drive) + pow(2.718281828, -x_asym/self.drive))
    
    def process_tanh(self, x: float) -> float:
        """Apply tanh directly."""
        return self.drive * math.tanh(x / self.drive)


import math


class NonLinearModels:
    """Collect nonlinear device models."""
    
    def __init__(self):
        self.jfet_vcr = JFET_VCR_Model()
        self.diode_1ss355 = DiodeModel(Is=1e-9, N=1.05, Rs=0.5, Cjo=2e-12)
        self.diode_schottky = DiodeModel(Is=1e-9, N=1.05, Rs=0.3, Cjo=1e-12)
        self.opamp_sat = OpAmpSaturation()
        self.soft_clip = SoftClipper()
    
    def generate_jfet_vcr_vult(self, instance_name: str = "jfet_vcr") -> str:
        """Generate a JFET voltage-controlled resistor."""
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
      // Triode
      return Beta * (2.0 * vgs_th * vds - vds * vds);
    }}
  }}
}}'''

    def generate_diode_vult(self, instance_name: str = "diode", model: str = "1SS355") -> str:
        """Generate a diode model."""
        if model == "1SS355":
            Is, N, Rs = 1e-9, 1.05, 0.5
        elif model == "SCHOTTKY":
            Is, N, Rs = 1e-9, 1.05, 0.3
        else:
            Is, N, Rs = 1e-12, 1.0, 0.0  # Generic 1N4148
        
        return f'''// Diode {model} model
fun {instance_name}_do(v:real) : real {{
  mem Is = {Is:.2e};
  mem N = {N};
  mem Vt = 0.02585;
  mem Rs = {Rs};
  
  // Exponential model with series resistance
  // I = Is * (exp((V - I*Rs)/(N*Vt)) - 1)
  // Approximate with one Newton iteration.
  mem i_est = Is * (pow(2.718281828, v / (N * Vt)) - 1.0);
  mem v_drop = i_est * Rs;
  return Is * (pow(2.718281828, (v - v_drop) / (N * Vt)) - 1.0);
}}'''

    def generate_opamp_sat_vult(self, instance_name: str = "opamp_sat") -> str:
        """Generate an op-amp with saturation."""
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
        """Generate a soft clipper."""
        return f'''// Soft clipper (tanh-based distortion)
fun {instance_name}_do(x:real, drive:real) : real {{
  return drive * tanh(x / drive);
}}'''

    def generate_all(self) -> str:
        """Emit all models as a Vult library."""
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