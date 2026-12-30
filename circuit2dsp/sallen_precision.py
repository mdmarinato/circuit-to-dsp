"""Experimental high-Q two-word Sallen-Key sources, not export profiles."""
import math

from circuit2dsp.second_order import (SecondOrderPrecisionError,_target_bounds,
                                      second_order_model,sallen_key_terms)


def split_coefficient(value):
    """Dyadic coarse word; residual word reduces decimal cancellation.

    Round to a 2^-10 grid, so bounded coarse coefficients are exact
    binary32 and have a short exact decimal representation. The
    remaining word still incurs native coefficient/operation rounding.
    """
    if not math.isfinite(value) or abs(value)>4:
        raise SecondOrderPrecisionError("Two-word coefficient outside experimental bounds.")
    high=round(value*1024)/1024
    return high,value-high


def split_bounds(value):
    high,low=split_coefficient(value)
    h0,h1=_target_bounds(high)
    l0,l1=_target_bounds(low)
    return h0+l0,h1+l1


def _guard_direct(f1,f2):
    f1_lo,f1_hi=split_bounds(f1)
    f2_lo,f2_hi=split_bounds(f2)
    a1_lo,a1_hi=-f1_hi,-f1_lo
    a2_lo,a2_hi=-f2_hi,-f2_lo
    if not (-1<a2_lo and a2_hi<1 and 1+a1_lo+a2_lo>0 and 1-a1_hi+a2_lo>0):
        raise SecondOrderPrecisionError("Two-word direct target stability is not guaranteed.")


def _guard_delta(k,r):
    k_lo,k_hi=split_bounds(k)
    r_lo,r_hi=split_bounds(r)
    if not (k_lo>0 and r_lo>0 and r_hi<2 and 4-k_hi-2*r_hi>0):
        raise SecondOrderPrecisionError("Two-word delta target stability is not guaranteed.")


class _PairSource:
    """Generate the explicit ordered pair operations for actual Vult tests."""
    def __init__(self):
        self.lines=[]

    def val(self,name,expr):
        self.lines.append(f"  val {name} = {expr};")
        return name

    def twosum(self,prefix,a,b):
        total=self.val(prefix+"s",f"{a} + ({b})")
        recovered=self.val(prefix+"b",f"{total} - ({a})")
        error=self.val(prefix+"e",f"(({a}) - ({total} - {recovered})) + (({b}) - {recovered})")
        return total,error

    def product(self,index,coefficient,value_hi,value_lo):
        prefix=f"p{index}_"
        high,low=split_coefficient(coefficient)
        c=self.val(prefix+"c",f"({high:.16e})")
        l=self.val(prefix+"l",f"({low:.16e})")
        # Dekker-style split of the state for binary32 with 4097.
        # It is not an error-free guarantee for other targets or
        # subnormal/overflow inputs. Actual emitted arithmetic is tested.
        t=self.val(prefix+"t",f"({value_hi}) * 4097.0")
        ah=self.val(prefix+"ah",f"{t} - ({t} - ({value_hi}))")
        al=self.val(prefix+"al",f"({value_hi}) - {ah}")
        prod=self.val(prefix+"prod",f"{c} * ({value_hi})")
        err=self.val(prefix+"err",f"(({c} * {ah} - {prod}) + {c} * {al})"
                     f" + {l} * ({value_hi}) + {c} * ({value_lo}) + {l} * ({value_lo})")
        return self.twosum(prefix,prod,err)

    def add(self,index,a,b):
        prefix=f"a{index}_"
        high,error=self.twosum(prefix+"h_",a[0],b[0])
        low=self.val(prefix+"low",f"({a[1]}) + ({b[1]}) + {error}")
        return self.twosum(prefix+"r_",high,low)

    def finish(self,mem,updates,output,form):
        declarations="\n".join(f"  mem {name};" for name in mem)
        lines="\n".join(self.lines+updates)
        return f"""// Experimental high-Q two-word Sallen-Key {form}, 48000 Hz.
fun filter_sample(x:real, setting:real) : real {{
{declarations}
{lines}
  return {output[0]} + {output[1]};
}}
fun process(x:real) : real {{ return filter_sample(x, 1.0); }}
fun noteOn(note:int, velocity:int, channel:int) {{}}
fun noteOff(note:int, channel:int) {{}}
fun controlChange(control:int, value:int, channel:int) {{}}
"""


class _OrderedPairSource(_PairSource):
    """Explicit binary operation boundaries, tested in emitted native code."""
    def twosum(self,prefix,a,b):
        total=self.val(prefix+"s",f"{a} + ({b})")
        recovered=self.val(prefix+"b",f"{total} - ({a})")
        a_tail=self.val(prefix+"at",f"{total} - {recovered}")
        a_error=self.val(prefix+"ae",f"({a}) - {a_tail}")
        b_error=self.val(prefix+"be",f"({b}) - {recovered}")
        return total,self.val(prefix+"e",f"{a_error} + {b_error}")

    def product(self,index,coefficient,value_hi,value_lo):
        prefix=f"p{index}_"
        high,low=split_coefficient(coefficient)
        c=self.val(prefix+"c",f"({high:.16e})")
        l=self.val(prefix+"l",f"({low:.16e})")
        t=self.val(prefix+"t",f"({value_hi}) * 4097.0")
        t_sub=self.val(prefix+"ts",f"{t} - ({value_hi})")
        ah=self.val(prefix+"ah",f"{t} - {t_sub}")
        al=self.val(prefix+"al",f"({value_hi}) - {ah}")
        prod=self.val(prefix+"prod",f"{c} * ({value_hi})")
        ph=self.val(prefix+"ph",f"{c} * {ah}")
        e0=self.val(prefix+"e0",f"{ph} - {prod}")
        pl=self.val(prefix+"pl",f"{c} * {al}")
        e1=self.val(prefix+"e1",f"{e0} + {pl}")
        lh=self.val(prefix+"lh",f"{l} * ({value_hi})")
        e2=self.val(prefix+"e2",f"{e1} + {lh}")
        hl=self.val(prefix+"hl",f"{c} * ({value_lo})")
        e3=self.val(prefix+"e3",f"{e2} + {hl}")
        ll=self.val(prefix+"ll",f"{l} * ({value_lo})")
        err=self.val(prefix+"err",f"{e3} + {ll}")
        return self.twosum(prefix,prod,err)

    def add(self,index,a,b):
        prefix=f"a{index}_"
        high,error=self.twosum(prefix+"h_",a[0],b[0])
        ll=self.val(prefix+"ll",f"({a[1]}) + ({b[1]})")
        low=self.val(prefix+"low",f"{ll} + {error}")
        return self.twosum(prefix+"r_",high,low)


def experimental_two_word_sallen_source(graph,*,form,ordered=False):
    """Explicit separate comparison forms; no search/fallback or default change."""
    # Preserve every original topology and ordinary target guard.
    kind,_,_=second_order_model(graph)
    if kind!="sallen_key":
        raise ValueError("Two-word experiment requires ideal unity-gain Sallen-Key.")
    linear,quadratic=sallen_key_terms(graph)
    p,q=linear*96_000,quadratic*96_000**2
    d=1+p+q
    if not math.isfinite(d) or min(p,q)<=0 or not p*p<q:
        raise ValueError("Two-word experiment requires the bounded high-Q stratum (Q>1).")
    builder=_OrderedPairSource() if ordered else _PairSource()
    if form=="direct":
        coefficients=(1/d,2/d,1/d,-(2-2*q)/d,-(1-p+q)/d)
        _guard_direct(*coefficients[-2:])
        inputs=(("x","0.0"),("x1","0.0"),("x2","0.0"),("y1","l1"),("y2","l2"))
        total=None
        for i,(coefficient,(vh,vl)) in enumerate(zip(coefficients,inputs,strict=True)):
            part=builder.product(i,coefficient,vh,vl)
            total=part if total is None else builder.add(i,total,part)
        return builder.finish(("x1","x2","y1","y2","l1","l2"),
                              ["  y2 = y1;","  l2 = l1;",f"  y1 = {total[0]};",
                               f"  l1 = {total[1]};","  x2 = x1;","  x1 = x;"],total,form+(" ordered" if ordered else ""))
    if form!="signed":
        raise ValueError("Select explicit direct or signed two-word form.")
    k,r=(4*q/d if q<1 else 4/d),2*p/d
    _guard_delta(k,r)
    if q<1:
        f1=builder.val("f1","x-x2")
        f2=builder.val("f2","x-2.0*x1+x2")
        drive=builder.add(0,builder.product(0,-p/d,f1,"0.0"),builder.product(1,-q/d,f2,"0.0"))
        inc=builder.add(1,builder.add(2,drive,builder.product(2,k,"e","le")),
                        builder.product(3,r,"w","lw"))
        nw=builder.add(3,("-w","-lw"),inc)
        ne=builder.add(4,("-e","-le"),nw)
        out=builder.add(5,("x","0.0"),ne)
    else:
        f=builder.val("f","x+2.0*x1+x2")
        drive=builder.product(0,1/d,f,"0.0")
        inc=builder.add(0,builder.add(1,drive,builder.product(1,-k,"e","le")),
                        builder.product(2,-r,"w","lw"))
        nw=builder.add(2,("w","lw"),inc)
        ne=builder.add(3,("e","le"),nw)
        out=ne
    return builder.finish(("x1","x2","e","w","le","lw"),
                          [f"  e = {ne[0]};",f"  le = {ne[1]};",
                           f"  w = {nw[0]};",f"  lw = {nw[1]};",
                           "  x2 = x1;","  x1 = x;"],out,form+(" ordered" if ordered else ""))
