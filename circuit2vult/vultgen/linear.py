#!/usr/bin/env python3
"""Prototype linear circuit generation using modified nodal analysis and trapezoidal integration."""

import numpy as np
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass, field
from collections import defaultdict
import re


@dataclass
class LinearComponent:
    """Linear component used in nodal analysis."""
    nome: str
    tipo: str  # Passive elements and independent or controlled sources
    nos: List[int]  # Node indices with ground at zero
    valor: float
    modelo: str = ""  # Control parameters such as gain


@dataclass(frozen=True)
class CapacitorBranch:
    """An oriented, original capacitor branch; node zero is ground."""
    name: str
    positive: int
    negative: int
    farads: float


@dataclass(frozen=True)
class InductorBranch:
    """An oriented inductor with an explicit branch-current unknown."""
    name: str
    positive: int
    negative: int
    henries: float
    row: int


@dataclass(frozen=True)
class VoltageBranch:
    """An oriented algebraic current through an independent or controlled voltage branch."""
    name: str
    positive: int
    negative: int
    row: int
    kind: str


@dataclass
class MNASystem:
    """MNA system C dx/dt + G x = B u, with node voltages then source currents."""
    G: np.ndarray  # Conductance matrix
    C: np.ndarray  # Storage matrix: capacitance and inductance
    B: np.ndarray  # Independent voltage/current input matrix
    node_map: Dict[str, int]  # Node indices by name
    voltage_sources: List[str]  # Ordered voltage-defined branch-current names
    capacitor_nodes: List[int]  # Nodes with capacitors to ground
    input_sources: List[str] = field(default_factory=list)  # Ordered columns of B
    capacitor_branches: List[CapacitorBranch] = field(default_factory=list)
    inductor_branches: List[InductorBranch] = field(default_factory=list)
    voltage_branches: List[VoltageBranch] = field(default_factory=list)


class LinearCircuitToVult:
    """Build a linear circuit and emit experimental Vult code."""
    
    def __init__(self, sample_rate: float = 48000.0):
        self.sample_rate = sample_rate
        self.dt = 1.0 / sample_rate
        self.components: List[LinearComponent] = []
        self.node_names: List[str] = ["GND"]  # Index zero is ground.
        self.node_to_idx: Dict[str, int] = {"GND": 0, "0": 0}
        self.next_node_idx = 1
        self.v_source_names: List[str] = []
        self.state_vars: List[str] = []  # Capacitor state variables
    
    def add_node(self, name: str) -> int:
        """Register a node and return its index."""
        if name not in self.node_to_idx:
            self.node_to_idx[name] = self.next_node_idx
            self.node_names.append(name)
            self.next_node_idx += 1
        return self.node_to_idx[name]
    
    def get_node_idx(self, name: str) -> int:
        return self.node_to_idx.get(name, self.add_node(name))
    
    def add_resistor(self, name: str, n1: str, n2: str, value: float):
        """Add conductance 1/R between two nodes."""
        idx1, idx2 = self.get_node_idx(n1), self.get_node_idx(n2)
        self.components.append(LinearComponent(name, 'R', [idx1, idx2], 1.0/value))
    
    def add_capacitor(self, name: str, n1: str, n2: str, value: float):
        """Add capacitance between two nodes."""
        idx1, idx2 = self.get_node_idx(n1), self.get_node_idx(n2)
        self.components.append(LinearComponent(name, 'C', [idx1, idx2], value))
        # Track the non-ground terminal as a state variable.
        if idx1 == 0 and idx2 != 0:
            self.state_vars.append(f"mem_{name}")
        elif idx2 == 0 and idx1 != 0:
            self.state_vars.append(f"mem_{name}")
    
    def add_inductor(self, name: str, n1: str, n2: str, value: float):
        """Add a positive finite inductance and an oriented current state."""
        if not np.isfinite(value) or value <= 0 or n1 == n2:
            raise ValueError("Inductance requires distinct terminals and a positive finite value.")
        idx1, idx2 = self.get_node_idx(n1), self.get_node_idx(n2)
        if idx1 == idx2:
            raise ValueError("Inductance requires distinct terminals.")
        self.components.append(LinearComponent(name, 'L', [idx1, idx2], value))

    def add_vsource(self, name: str, n1: str, n2: str, value: float = 0):
        """Add an independent voltage source."""
        idx1, idx2 = self.get_node_idx(n1), self.get_node_idx(n2)
        self.components.append(LinearComponent(name, 'V', [idx1, idx2], value))
        self.v_source_names.append(name)
    
    def add_isource(self, name: str, n1: str, n2: str, value: float):
        """Add an independent current source from n1 to n2."""
        idx1, idx2 = self.get_node_idx(n1), self.get_node_idx(n2)
        self.components.append(LinearComponent(name, 'I', [idx1, idx2], value))
    
    def add_vcvs(self, name: str, n_out_p: str, n_out_n: str, 
                 n_ctrl_p: str, n_ctrl_n: str, gain: float):
        """Add a voltage-controlled voltage source."""
        self.components.append(LinearComponent(
            name, 'E', 
            [self.get_node_idx(n_out_p), self.get_node_idx(n_out_n),
             self.get_node_idx(n_ctrl_p), self.get_node_idx(n_ctrl_n)],
            gain
        ))
    
    def add_vccs(self, name: str, n_out_p: str, n_out_n: str,
                 n_ctrl_p: str, n_ctrl_n: str, gm: float):
        """Add a voltage-controlled current source with transconductance gm."""
        self.components.append(LinearComponent(
            name, 'G',
            [self.get_node_idx(n_out_p), self.get_node_idx(n_out_n),
             self.get_node_idx(n_ctrl_p), self.get_node_idx(n_ctrl_n)],
            gm
        ))
    
    def add_ideal_opamp_constraint(self, name: str, n_out: str, n_inv: str, n_ninv: str):
        """Exact linear null-input constraint; output current remains an unknown.

        The model imposes V(+) = V(-) with no input current or finite
        rails. It is an explicit ideal-feedback model, not an inferred
        physical amplifier or a finite-gain approximation.
        """
        out,inv,noninv=(self.get_node_idx(n) for n in (n_out,n_inv,n_ninv))
        if out==0 or inv==noninv:
            raise ValueError("Ideal constraint requires non-ground output and distinct inputs.")
        self.components.append(LinearComponent(name,"O",[out,inv,noninv],0.))

    def add_opamp_ideal(self, name: str, n_out: str, n_inv: str, n_ninv: str, 
                        vcc: str, vee: str):
        """Approximate an ideal op-amp with a high finite voltage gain."""
        self.add_vcvs(f"{name}_amp", n_out, vee, n_ninv, n_inv, 1e6)
        # The linear model assumes unlimited supply rails.
    
    def build_mna(self) -> MNASystem:
        """Assemble the experimental R/L/C/V/I/G/E/O matrices.

        Independent voltage sources precede independent current sources
        in the columns of B. Voltage-defined branch currents (independent
        V, then controlled E or O) precede inductor branch currents after
        node voltages. Currents are positive from the first terminal to
        the second. Independent
        source values are supplied by the caller as u, not baked into B.
        Unsupported stamps must not silently disappear from the circuit.
        """
        n_nodes = len(self.node_names) - 1  # Exclude ground.
        current_sources = [part.nome for part in self.components if part.tipo == "I"]
        controlled_sources = [part.nome for part in self.components if part.tipo in {"E","O"}]
        voltage_sources = self.v_source_names + controlled_sources
        input_sources = self.v_source_names + current_sources
        inductors = [part for part in self.components if part.tipo == "L"]
        source_names = voltage_sources + current_sources + [part.nome for part in inductors]
        if len({name.casefold() for name in source_names}) != len(source_names):
            raise ValueError("Source names must be unique.")

        # One unknown per non-ground node and voltage-defined branch.
        N = n_nodes + len(voltage_sources) + len(inductors)
        G = np.zeros((N, N))
        C = np.zeros((N, N))
        B = np.zeros((N, len(input_sources)))

        # Separate branch-current rows from independent stimulus columns.
        vsrc_to_idx = {name: i for i, name in enumerate(voltage_sources)}
        input_to_idx = {name: i for i, name in enumerate(input_sources)}
        inductor_branches = [InductorBranch(part.nome, *part.nos, part.valor,
                                            n_nodes + len(voltage_sources) + i)
                             for i, part in enumerate(inductors)]
        inductor_rows = {branch.name: branch.row for branch in inductor_branches}

        for comp in self.components:
            if comp.tipo == 'R':
                g = comp.valor  # Conductance
                n1, n2 = comp.nos
                if n1 != 0 and n2 != 0:
                    G[n1-1, n1-1] += g
                    G[n2-1, n2-1] += g
                    G[n1-1, n2-1] -= g
                    G[n2-1, n1-1] -= g
                elif n1 != 0:
                    G[n1-1, n1-1] += g
                elif n2 != 0:
                    G[n2-1, n2-1] += g
            
            elif comp.tipo == 'C':
                c = comp.valor
                n1, n2 = comp.nos
                if n1 != 0 and n2 != 0:
                    C[n1-1, n1-1] += c
                    C[n2-1, n2-1] += c
                    C[n1-1, n2-1] -= c
                    C[n2-1, n1-1] -= c
                elif n1 != 0:
                    C[n1-1, n1-1] += c
                elif n2 != 0:
                    C[n2-1, n2-1] += c
            
            elif comp.tipo == "L":
                row = inductor_rows[comp.nome]
                for node, sign in zip(comp.nos, (1, -1)):
                    if node:
                        G[node-1, row] += sign  # KCL: positive current leaves n1.
                        G[row, node-1] -= sign  # L di/dt = V(n1) - V(n2).
                C[row, row] = comp.valor

            elif comp.tipo in {"V", "E"}:
                n1, n2 = comp.nos[:2]
                row = n_nodes + vsrc_to_idx[comp.nome]
                for node, sign in ((n1, 1), (n2, -1)):
                    if node != 0:
                        G[node - 1, row] += sign
                        G[row, node - 1] += sign
                if comp.tipo == "V":
                    B[row, input_to_idx[comp.nome]] = 1
                else:
                    # V(out+) - V(out-) - gain * (V(ctrl+) - V(ctrl-)) = 0.
                    for node, sign in zip(comp.nos[2:], (-1, 1)):
                        if node != 0:
                            G[row, node - 1] += sign * comp.valor

            elif comp.tipo == "O":
                out,inv,noninv=comp.nos
                row=n_nodes+vsrc_to_idx[comp.nome]
                G[out-1,row]+=1.  # Output branch current leaves OUT.
                # Exact nullator input constraint, no input KCL current.
                if noninv:
                    G[row,noninv-1]+=1.
                if inv:
                    G[row,inv-1]-=1.

            elif comp.tipo == "I":
                # Positive current flowing from n1 into n2 is a sink at n1.
                for node, sign in zip(comp.nos, (-1, 1)):
                    if node != 0:
                        B[node - 1, input_to_idx[comp.nome]] += sign

            elif comp.tipo == 'G':  # VCCS
                gm = comp.valor
                n_out_p, n_out_n, n_ctrl_p, n_ctrl_n = comp.nos
                # I_out = gm * (V_ctrl_p - V_ctrl_n)
                # Stamp: G[out_p, ctrl_p] += gm, G[out_p, ctrl_n] -= gm, etc.
                for out_n, ctrl_n, sign in [(n_out_p, n_ctrl_p, 1), (n_out_p, n_ctrl_n, -1),
                                             (n_out_n, n_ctrl_p, -1), (n_out_n, n_ctrl_n, 1)]:
                    if out_n != 0 and ctrl_n != 0:
                        G[out_n-1, ctrl_n-1] += sign * gm
                    elif out_n != 0:
                        pass  # Ground control
            
            else:
                raise NotImplementedError(
                    f"Experimental MNA does not implement the {comp.tipo} stamp."
                )

        voltage_parts = {part.nome:part for part in self.components if part.tipo in {"V","E","O"}}
        voltage_branches = [VoltageBranch(name, voltage_parts[name].nos[0],
                                          0 if voltage_parts[name].tipo=="O" else voltage_parts[name].nos[1],
                                          n_nodes+i,voltage_parts[name].tipo)
                            for i,name in enumerate(voltage_sources)]
        capacitor_branches = [CapacitorBranch(part.nome, *part.nos, part.valor)
                              for part in self.components if part.tipo == "C"]
        return MNASystem(G, C, B, self.node_to_idx.copy(), voltage_sources,
                         self.state_vars.copy(), input_sources, capacitor_branches, inductor_branches, voltage_branches)
    
    def discretize_trapezoidal(self, mna: MNASystem) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Return A, A_prev, B_disc where A x[n] = A_prev x[n-1] + B_disc (u[n]+u[n-1])."""
        n = mna.G.shape[0]
        dt = self.dt
        
        # Discrete system matrices
        # A * x[n] = A_prev * x[n-1] + B_disc * (u[n] + u[n-1])
        A = mna.C / dt + mna.G / 2
        A_prev = mna.C / dt - mna.G / 2
        B_disc = mna.B / 2
        
        return A, A_prev, B_disc
    
    def generate_vult_code(self, block_name: str, inputs: List[str], outputs: List[str],
                           state_names: List[str]) -> str:
        """Generate a Vult scaffold for a linear block."""
        lines = []
        lines.append(f"// {block_name} - Linear Circuit (Auto-generated)")
        lines.append(f"// Sample rate: {self.sample_rate} Hz")
        lines.append("")
        
        # Internal function
        args = ", ".join(inputs)
        if args:
            lines.append(f"fun {block_name}_do({args}) : {', '.join(outputs)} {{")
        else:
            lines.append(f"fun {block_name}_do() : {', '.join(outputs)} {{")
        
        # Persistent state
        for state in state_names:
            lines.append(f"  mem {state} = 0.0;")
        
        lines.append("")
        lines.append("  // Constants")
        lines.append(f"  mem dt = {self.dt:.10f};")
        lines.append("")
        lines.append("  // Processing")
        lines.append("  // TODO: Implement MNA state equations")
        lines.append("  // v[n] = A_inv * (A_prev * v[n-1] + B * u_avg)")
        lines.append("")
        
        # Placeholder outputs
        for out in outputs:
            lines.append(f"  mem {out} = 0.0;")
        
        lines.append("")
        lines.append(f"  return {', '.join(outputs)};")
        lines.append("}")
        lines.append("")
        
        # Wrapper process (empty body)
        lines.append(f"process {block_name}({args}) {{")
        lines.append("}")
        lines.append("")
        
        return "\n".join(lines)
    
    def generate_state_space_vult(self, block_name: str, 
                                    A: np.ndarray, A_prev: np.ndarray, B: np.ndarray,
                                    input_nodes: List[int], output_nodes: List[int],
                                    state_nodes: List[int],
                                    input_names: List[str], output_names: List[str],
                                    state_names: List[str]) -> str:
        """Emit a state-space model with capacitor voltages as state variables."""
        lines = []
        lines.append(f"// {block_name} - State Space (Auto-generated from MNA)")
        lines.append(f"// Sample rate: {self.sample_rate} Hz")
        lines.append("")
        
        n_states = len(state_nodes)
        n_inputs = len(input_nodes)
        n_outputs = len(output_nodes)
        
        if n_states == 0:
            return self.generate_vult_code(block_name, input_names, output_names, state_names)
        
        # Extract state submatrices.
        # Assume the state nodes come first.
        # Non-ground nodes precede voltage sources.
        
        # Use canonical form.
        args = ", ".join(input_names)
        if args:
            lines.append(f"fun {block_name}_do({args}) : {', '.join(output_names)} {{")
        else:
            lines.append(f"fun {block_name}_do() : {', '.join(output_names)} {{")
        
        # State
        for sname in state_names:
            lines.append(f"  mem {sname} = 0.0;")
        
        lines.append("")
        lines.append("  // Discrete matrices (pre-computed)")
        lines.append(f"  mem dt = {self.dt:.10f};")
        lines.append("")
        
        # State transition coefficients
        lines.append("  // Ad matrix")
        for i in range(n_states):
            for j in range(n_states):
                # TODO: Compute A_inv times A_prev.
                val = 0.0 if i != j else 1.0
                lines.append(f"  mem Ad_{i}_{j} = {val:.6f};")
        
        lines.append("")
        lines.append("  // Bd matrix")
        for i in range(n_states):
            for j in range(n_inputs):
                val = 0.0
                lines.append(f"  mem Bd_{i}_{j} = {val:.6f};")
        
        lines.append("")
        lines.append("  // Cd matrix")
        for i in range(n_outputs):
            for j in range(n_states):
                val = 1.0 if i == j and j < n_states else 0.0
                lines.append(f"  mem Cd_{i}_{j} = {val:.6f};")
        
        lines.append("")
        lines.append("  // Dd matrix")
        for i in range(n_outputs):
            for j in range(n_inputs):
                val = 0.0
                lines.append(f"  mem Dd_{i}_{j} = {val:.6f};")
        
        lines.append("")
        lines.append("  // State update")
        for i, sname in enumerate(state_names):
            expr = f"{sname}"
            # x_new = sum(Ad_ij * x_j) + sum(Bd_ij * u_j)
            terms = []
            for j in range(n_states):
                if j < len(state_names):
                    terms.append(f"Ad_{i}_{j} * {state_names[j]}")
            for j, iname in enumerate(input_names):
                terms.append(f"Bd_{i}_{j} * {iname}")
            if terms:
                expr = " + ".join(terms)
            lines.append(f"  {sname} = {expr};")
        
        lines.append("")
        lines.append("  // Outputs")
        for i, oname in enumerate(output_names):
            terms = []
            for j in range(n_states):
                if j < len(state_names):
                    terms.append(f"Cd_{i}_{j} * {state_names[j]}")
            for j, iname in enumerate(input_names):
                terms.append(f"Dd_{i}_{j} * {iname}")
            if terms:
                lines.append(f"  mem {oname} = {' + '.join(terms)};")
            else:
                lines.append(f"  mem {oname} = 0.0;")
        
        lines.append("")
        lines.append(f"  return {', '.join(output_names)};")
        lines.append("}")
        lines.append("")
        
        # Wrapper process (empty body)
        lines.append(f"process {block_name}({args}) {{")
        lines.append("}")
        lines.append("")
        
        return "\n".join(lines)


def create_rc_filter_example() -> str:
    """Build a first-order RC low-pass example."""
    conv = LinearCircuitToVult(48000)
    
    # Vin -> R -> Vout -> C -> GND
    conv.add_node("vin")
    conv.add_node("vout")
    conv.add_resistor("R1", "vin", "vout", 10000)  # 10k
    conv.add_capacitor("C1", "vout", "GND", 100e-9)  # 100nF
    
    return conv.generate_vult_code("rc_lpf", ["vin"], ["vout"], ["mem_C1"])


def create_sallen_key_lpf_example() -> str:
    """Build a second-order Sallen-Key low-pass example."""
    conv = LinearCircuitToVult(48000)
    
    # Nodes are vin, v1, v2 and vout.
    conv.add_node("vin")
    conv.add_node("v1")
    conv.add_node("v2")
    conv.add_node("vout")
    
    # R1: vin -> v1
    conv.add_resistor("R1", "vin", "v1", 10000)
    # C1: v1 -> GND
    conv.add_capacitor("C1", "v1", "GND", 100e-9)
    # R2: v1 -> v2
    conv.add_resistor("R2", "v1", "v2", 10000)
    # C2: v2 -> vout
    conv.add_capacitor("C2", "v2", "vout", 100e-9)
    # Approximate a unity-gain buffer with a high-gain VCVS.
    conv.add_vcvs("OA1", "vout", "GND", "v2", "GND", 1e6)
    
    return conv.generate_vult_code("sallen_key_lpf", ["vin"], ["vout"], ["mem_C1", "mem_C2"])


if __name__ == "__main__":
    print("=== RC Lowpass ===")
    print(create_rc_filter_example())
    print()
    print("=== Sallen-Key LPF ===")
    print(create_sallen_key_lpf_example())