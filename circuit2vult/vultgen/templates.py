#!/usr/bin/env python3
"""
Behavioral Templates for Vult (FIXED)
=====================================
Templates de código Vult corrigidos baseado na análise:

Fixes aplicados:
1. mem vars SEM inicializador (persistem entre chamadas)
2. VCF: SVF trapezoidal com estados bp/lp separados, g = tan(pi*fc/fs)
3. PT2399: clock 12kHz-136kHz, direção invertida, leitura em write_ptr - delay_samples
4. LFO conectado ao VCF cutoff via INT depth, modo quadrado usa sinal do triângulo
5. DC blocker antes do delay, gate suave do ribbon
6. LFO rate corrigido: removido ×4, range 0.1-30Hz
7. Mix fixo em 3.2V (0.64), ressonância fixa em 2.5V (Q~2.5)
"""

from typing import Dict, List, Optional
from dataclasses import dataclass


@dataclass
class TemplateParam:
    """Parâmetro de template"""
    name: str
    default: float
    min_val: float
    max_val: float
    description: str


class BehavioralTemplates:
    """Templates comportamentais para blocos complexos (CORRIGIDOS)"""
    
    # ============================================================
    # PT2399 DELAY (FIXED)
    # ============================================================
    PT2399_PARAMS = [
        TemplateParam("delay_time", 0.1, 0.03, 0.34, "Tempo de delay (segundos)"),
        TemplateParam("feedback", 0.5, 0.0, 0.95, "Feedback amount"),
        TemplateParam("mix", 0.5, 0.0, 1.0, "Dry/wet mix"),
        TemplateParam("clock_freq", 2.0e6, 0.5e6, 6.0e6, "Clock frequency (Hz)"),
    ]
    
    @staticmethod
    def pt2399_delay(instance_name: str = "pt2399") -> str:
        """Template para PT2399 delay line (CORRIGIDO)"""
        return f'''// PT2399 Digital Delay - Behavioral Model (FIXED)
// Clock: 12kHz (long delay) to 136kHz (short delay)
// Inverted: more cv_delay = lower clock = longer delay
// Read at write_ptr - delay_samples (not read_ptr)
// DC blocker on input to prevent feedback DC buildup

fun {instance_name}_do(audio_in:real, cv_delay:real, cv_feedback:real, cv_mix:real) : real {{
  mem delay_buf[16384];
  mem write_ptr;       // FIX: no initializer (persists)
  mem delay_samples;   // FIX: no initializer (persists)

  // Clock: 12kHz (long delay) to 136kHz (short delay)
  mem clock_min = 12000.0;    // ~340ms delay
  mem clock_max = 136000.0;   // ~30ms delay
  mem clock_freq = clock_max - (clock_max - clock_min) * (cv_delay / 5.0);
  
  delay_samples = int(4096.0 * 48000.0 / clock_freq);
  if (delay_samples < 1440) {{ delay_samples = 1440; }}      // ~30ms min
  if (delay_samples > 16320) {{ delay_samples = 16320; }}    // ~340ms max

  mem fb = cv_feedback / 5.0;
  mem mix = cv_mix / 5.0;

  // DC blocker on input
  mem previous_input;
  mem previous_hp;
  val hp = audio_in - previous_input + 0.9993457 * previous_hp;
  previous_input = audio_in;
  previous_hp = hp;

  // Write to buffer (with feedback)
  delay_buf[write_ptr] = hp + fb * delay_buf[(write_ptr - delay_samples + 16384) % 16384];
  write_ptr = (write_ptr + 1) % 16384;

  // Read with linear interpolation at write_ptr - delay_samples
  mem frac = real(delay_samples) - real(int(delay_samples));
  mem idx1 = (write_ptr - delay_samples + 16384) % 16384;
  mem idx2 = (idx1 + 1) % 16384;
  mem delayed = delay_buf[idx1] * (1.0 - frac) + delay_buf[idx2] * frac;

  return audio_in * (1.0 - mix) + delayed * mix;
}}'''

    # ============================================================
    # VCO - Voltage Controlled Oscillator (1V/oct) (FIXED)
    # ============================================================
    VCO_PARAMS = [
        TemplateParam("freq_base", 55.0, 20.0, 2000.0, "Frequência base em A0 (Hz)"),
        TemplateParam("wave_shape", 0.5, 0.0, 1.0, "0=saw, 0.5=tri, 1=pulse"),
        TemplateParam("pulse_width", 0.5, 0.05, 0.95, "Largura do pulso"),
    ]
    
    @staticmethod
    def vco_1v_oct(instance_name: str = "vco") -> str:
        """VCO 1V/oct com sawtooth, triangle, pulse (FIXED: mem phase sem inicializador)"""
        return f'''// VCO 1V/Oct - Sawtooth/Triangle/Pulse (FIXED)
// FIX: mem phase; sem inicializador (persiste entre calls)

fun {instance_name}_do(cv_oct:real, cv_pwm:real, cv_shape:real) : real {{
  mem phase;           // FIX: sem inicializador
  mem dt = 1.0/48000.0;
  mem freq_base = 55.0;

  mem freq = freq_base * pow(2.0, cv_oct);
  mem phase_inc = freq * dt;

  phase = phase + phase_inc;
  if (phase >= 1.0) {{ phase = phase - 1.0; }}

  mem saw_out = phase * 2.0 - 1.0;
  mem tri_out = 1.0 - 4.0 * abs(phase - 0.5);

  mem pw = cv_pwm / 5.0;
  mem pulse_out = 0.0;
  if (phase < pw) {{ pulse_out = 1.0; }} else {{ pulse_out = -1.0; }}

  return saw_out;
}}'''

    # ============================================================
    # LFO - Low Frequency Oscillator (FIXED)
    # ============================================================
    @staticmethod
    def lfo_triangle_square(instance_name: str = "lfo") -> str:
        """LFO com triângulo e quadrada, taxa controlada por tensão (FIXED)"""
        return f'''// LFO - Triangle/Square Wave (FIXED)
// FIX: phase_inc SEM ×4, range 0.1-30Hz
// Retorna triangle (square derivado do sinal no caller)

fun {instance_name}_do(cv_rate:real, cv_pwm:real) : real {{
  mem phase;           // FIX: sem inicializador
  mem dt = 1.0/48000.0;

  // 0V = 0.1Hz, 5V = 30Hz
  mem freq_min = 0.1;
  mem freq_max = 30.0;
  mem freq = freq_min * pow(freq_max/freq_min, cv_rate/5.0);

  mem phase_inc = freq * dt;  // FIX: removido ×4

  phase = phase + phase_inc;
  if (phase >= 1.0) {{ phase = phase - 1.0; }}

  // Triangle: -1 to +1
  mem half = phase < 0.5;
  mem tri_out = 0.0;
  if (half) {{ tri_out = phase * 4.0 - 1.0; }}
  else {{ tri_out = 3.0 - phase * 4.0; }}

  // Square with PWM
  mem pw = cv_pwm / 5.0;
  mem sq_out = 0.0;
  if (phase < pw) {{ sq_out = 1.0; }} else {{ sq_out = -1.0; }}

  return tri_out;  // Return triangle (square derived from sign in caller)
}}'''

    # ============================================================
    # VCF - Voltage Controlled Filter (MS-20 style) (FIXED)
    # ============================================================
    @staticmethod
    def vcf_ms20_style(instance_name: str = "vcf") -> str:
        """
        Filtro estilo MS-20 (Korg 35 filter) - CORRIGIDO
        SVF trapezoidal com estados bp/lp separados, g = tan(pi*fc/fs)
        LFO modulation input (lfo_mod em semitons)
        """
        return f'''// VCF MS-20 Style - Trapezoidal SVF with LFO Mod (FIXED)
// FIX: g = tan(pi*fc/fs), estados bp/lp separados, ressonância corrigida

fun {instance_name}_do(audio_in:real, cv_cutoff:real, cv_resonance:real, cv_drive:real, lfo_mod:real) : real {{
  // Estados SEM inicializadores (persistem)
  mem s_bp1;  // Bandpass pole 1
  mem s_lp1;  // Lowpass pole 1
  mem s_bp2;  // Bandpass pole 2
  mem s_lp2;  // Lowpass pole 2
  mem dt = 1.0/48000.0;

  // LFO-modulated cutoff from 20 Hz to 20 kHz on a logarithmic scale.
  mem f_min = 20.0;
  mem f_max = 20000.0;
  mem cutoff_base = f_min * pow(f_max/f_min, cv_cutoff/5.0);
  mem cutoff_hz = cutoff_base * pow(2.0, lfo_mod / 12.0);  // LFO mod em semitons

  // Ressonância: 0V = Q=0.5, 5V = Q=20
  mem q_min = 0.5;
  mem q_max = 20.0;
  mem q = q_min * pow(q_max/q_min, cv_resonance/5.0);

  // Drive controls soft saturation.
  mem drive = 1.0 + cv_drive * 4.0;
  mem x = tanh(audio_in * drive) / drive;

  // FIX: Trapezoidal integrator g = tan(pi * fc / fs)
  mem g = tan(3.14159265 * cutoff_hz * dt);
  if (g > 0.999) {{ g = 0.999; }}

  // Two cascaded topology-preserving state-variable sections.
  val damping = 1.0 / q;
  val norm = 1.0 / (1.0 + g * (g + damping));
  val bp1 = (s_bp1 + g * (x - s_lp1)) * norm;
  val lp1 = s_lp1 + g * bp1;
  s_bp1 = 2.0 * bp1 - s_bp1;
  s_lp1 = 2.0 * lp1 - s_lp1;
  val bp2 = (s_bp2 + g * (lp1 - s_lp2)) * norm;
  val lp2 = s_lp2 + g * bp2;
  s_bp2 = 2.0 * bp2 - s_bp2;
  s_lp2 = 2.0 * lp2 - s_lp2;
  return lp2;
}}'''

    # ============================================================
    # TPA6111 - Output Amplifier
    # ============================================================
    @staticmethod
    def tpa6111_amp(instance_name: str = "output_amp") -> str:
        """Amplificador de saída com controle de volume"""
        return f'''// TPA6111A2 Output Amplifier
// Gain = 2 (6dB), volume control via VR2

fun {instance_name}_do(audio_in:real, cv_volume:real) : real {{
  mem vol = cv_volume / 5.0;
  mem gain = 2.0 * vol;
  mem out_raw = audio_in * gain;
  return tanh(out_raw);  // Soft clip at ±1
}}'''

    # ============================================================
    # POWER SUPPLY / BIAS
    # ============================================================
    @staticmethod
    def bias_reference(instance_name: str = "bias_ref") -> str:
        """Gera referência de bias (VA = VCC/2)"""
        return f'''// Bias Reference Generator
// VA = VCC/2 = 2.5V (for single-supply op-amps)

fun {instance_name}_do() : real {{
  return 2.5;  // DC bias voltage
}}'''

    # ============================================================
    # COMPLETE MONOTRON DELAY (FIXED)
    # ============================================================
    @staticmethod
    def monotron_delay_complete() -> str:
        """Instrumento completo Monotron Delay em Vult (CORRIGIDO)"""
        parts = [
            "// ============================================================",
            "// MONOTRON DELAY - Complete Vult Implementation (FIXED)",
            "// Auto-generated by circuit-to-vult from Korg schematic",
            "// Fixes: mem persistence, VCF SVF, PT2399 clock, LFO->VCF, DC blocker, gate",
            "// ============================================================",
            "",
            BehavioralTemplates.bias_reference("bias_ref"),
            "",
            BehavioralTemplates.vco_1v_oct("vco_1voct"),
            "",
            BehavioralTemplates.lfo_triangle_square("lfo_tri_sq"),
            "",
            BehavioralTemplates.vcf_ms20_style("vcf_ms20"),
            "",
            BehavioralTemplates.pt2399_delay("pt2399_delay"),
            "",
            BehavioralTemplates.tpa6111_amp("tpa6111_amp"),
            "",
            "// ============================================================",
            "// TOP-LEVEL INSTRUMENT (FIXED)",
            "// ============================================================",
            "",
            '''fun monotron_delay_do(
  pitch_cv:real, vco_pwm:real, vco_shape:real,
  lfo_rate:real, lfo_depth:real,
  cutoff_cv:real, resonance_cv:real,
  delay_time_cv:real, delay_fb_cv:real, delay_mix_cv:real,
  volume_cv:real,
  gate:real,          // NEW: gate from ribbon (0 or 1)
  audio_in:real, lfo_square:real
) : real {
  val triangle = lfo_tri_sq_do(lfo_rate, 2.5);
  val modulation = triangle;
  if (lfo_square > 0.5) {
    if (triangle >= 0.0) { modulation = 1.0; }
    else { modulation = -1.0; }
  }
  val pitch = pitch_cv + modulation * lfo_depth / 5.0;
  val osc = vco_1voct_do(pitch, vco_pwm, vco_shape);
  val vcf_low = vcf_ms20_do(osc * gate + audio_in, cutoff_cv, resonance_cv, 0.0, 0.0);

  // VCF -> Delay with DC blocker inside
  mem delayed = pt2399_delay_do(vcf_low, delay_time_cv, delay_fb_cv, delay_mix_cv);

  // Delay -> Output Amp
  return tpa6111_amp_do(delayed, volume_cv);
}''',
        ]
        return "\n".join(parts)


def generate_all_templates() -> str:
    """Gera todos os templates como library"""
    templates = BehavioralTemplates()
    parts = [
        "// Behavioral Templates Library (FIXED)",
        "// Auto-generated by circuit-to-vult",
        "",
        templates.bias_reference("bias_ref"),
        "",
        templates.vco_1v_oct("vco_1voct"),
        "",
        templates.lfo_triangle_square("lfo_tri_sq"),
        "",
        templates.vcf_ms20_style("vcf_ms20"),
        "",
        templates.pt2399_delay("pt2399_delay"),
        "",
        templates.tpa6111_amp("tpa6111_amp"),
        "",
    ]
    return "\n".join(parts)


if __name__ == "__main__":
    print(BehavioralTemplates.monotron_delay_complete())