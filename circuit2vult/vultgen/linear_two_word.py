"""Explicit pair-arithmetic experiment for bounded two-state MNA kernels."""
import math
from fractions import Fraction

import numpy as np

from circuit2dsp.sallen_precision import _PairSource,_OrderedPairSource,split_bounds
from circuit2vult.vultgen.linear_kernel import (
    TwoStateKernel,_coefficients_ok,_guard_jury_rectangle,_guard_two_state_target,
)


def normalized_coefficient(value):
    """Exact power-of-two normalization of the existing bounded coefficient."""
    if not _coefficients_ok((value,)):
        raise ValueError("Pair MNA coefficient outside original bounds.")
    if value==0.:
        return 0.,1.
    mantissa,exponent=math.frexp(value)
    if not -100<=exponent<=20:
        raise ValueError("Pair MNA coefficient exponent outside experimental bounds.")
    return mantissa,math.ldexp(1.,exponent)


def pair_bounds(value):
    mantissa,scale=normalized_coefficient(value)
    low,high=split_bounds(mantissa)
    factor=Fraction(scale)
    return low*factor,high*factor


class _ScaledPairSource(_PairSource):
    def scaled_product(self,index,coefficient,words):
        mantissa,scale=normalized_coefficient(coefficient)
        if mantissa==0.:
            return ("0.0","0.0")
        high,low=self.product(index,mantissa,*words)
        return (self.val(f"scale_{index}_hi",f"{high} * ({scale:.16e})"),
                self.val(f"scale_{index}_lo",f"{low} * ({scale:.16e})"))


class _OrderedScaledPairSource(_OrderedPairSource,_ScaledPairSource):
    """Ordered pair arithmetic with exact coefficient rescaling."""


def two_word_source(kernel,*,ordered=False):
    """Keep the scalar output; pairs are internal numerical state only."""
    if not isinstance(kernel,TwoStateKernel):
        raise ValueError("Pair MNA experiment requires exactly two states.")
    a=np.asarray(kernel.transition,dtype=float)
    _guard_two_state_target(a)
    b,c,d=kernel.drive,kernel.observe,kernel.direct
    if len(b)!=2 or len(c)!=2 or not _coefficients_ok([*a.ravel(),*b,*c,d]):
        raise ValueError("Pair MNA coefficients exceed original bounds.")
    _guard_jury_rectangle(*(pair_bounds(float(value)) for value in a.ravel()))
    builder=_OrderedScaledPairSource() if ordered else _ScaledPairSource()
    inputs=(("state0h","state0l"),("state1h","state1l"),builder.twosum("input_","x","previous_input"))
    states=[]
    for i in range(2):
        parts=[builder.scaled_product(3*i+j,float(k),v) for j,(k,v) in enumerate(zip((*a[i],b[i]),inputs,strict=True))]
        states.append(builder.add(2*i+1,builder.add(2*i,parts[0],parts[1]),parts[2]))
    out=[builder.scaled_product(6+i,k,v) for i,(k,v) in enumerate(zip((*c,d),(*states,("x","0.0")),strict=True))]
    y=builder.add(5,builder.add(4,out[0],out[1]),out[2])
    mem=("state0h","state0l","state1h","state1l","previous_input")
    updates=[f"  {name} = {value};" for name,value in zip(mem[:4],(*states[0],*states[1]),strict=True)]
    updates.append("  previous_input = x;")
    source=builder.finish(mem,updates,y,"two-state")
    header="// Experimental ordered two-word MNA state and observation, scalar output, 48000 Hz." if ordered else "// Experimental two-word MNA state and observation, scalar output, 48000 Hz."
    return source.replace("// Experimental high-Q two-word Sallen-Key two-state, 48000 Hz.",header,1)
