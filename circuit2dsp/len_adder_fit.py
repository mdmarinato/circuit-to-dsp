"""Experimental source-bound Adder signal approximation; not full hardware."""
import math
import numpy as np

RATES=(48000,96000,192000,384000)
SCALE_HZ=40000


def sections(fit,rate):
    """Map the measured real three-pole/complex-zero topology by bilinear map.

    Refuse a different polynomial population; do not silently invent topology.
    Gain is scaled at DC using the actual fitted numerator and denominator.
    """
    if rate not in RATES or fit.get("status")!="fit":
        raise ValueError("Require qualified stable fit and fixed rate.")
    b=np.asarray(fit["numerator"],dtype=float)
    a=np.asarray(fit["denominator"],dtype=float)
    if (b.shape!=(3,) or a.shape!=(4,) or not np.isfinite(b).all()
            or not np.isfinite(a).all() or a[0]!=1 or b[0]<=0):
        raise ValueError("Require finite measured 2/3 fit.")
    z=np.polynomial.polynomial.polyroots(b)
    p=np.polynomial.polynomial.polyroots(a)
    if (len(z)!=2 or len(p)!=3 or not np.isfinite(z).all() or not np.isfinite(p).all()
            or np.any(abs(p.imag)>1e-12) or np.any(p.real>=0)
            or not np.isclose(z[0],z[1].conjugate(),rtol=1e-12,atol=1e-12)):
        raise ValueError("Measured pole/zero topology differs.")
    k=rate/(math.pi*SCALE_HZ)
    zd=(k+z)/(k-z); pd=np.sort(((k+p)/(k-p)).real)
    if not np.isfinite(zd).all() or not np.isfinite(pd).all() or np.any(abs(pd)>=1):
        raise ValueError("Unstable or invalid discrete mapping.")
    n2=np.array([1.,-float(zd.sum().real),float(zd.prod().real)])
    d2=np.array([1.,-float(pd[0]+pd[1]),float(pd[0]*pd[1])])
    n1=np.array([1.,1.]);d1=np.array([1.,-float(pd[2])])
    gain=float(b[0]*d1.sum()*d2.sum()/(n1.sum()*n2.sum()))
    return ((n2*gain,d2),(n1,d1))


def joint_source(rows,rate,mask=(True,)*6):
    if (len(rows)!=6 or [r["driver"] for r in rows]!=list(range(1,7))
            or len({r["rail_v"] for r in rows})!=1
            or any(r["output"]!=(r["driver"]-1)//3+1 or not r["holdout_pass"] for r in rows)
            or len(mask)!=6 or any(type(v) is not bool for v in mask)):
        raise ValueError("Require ordered six qualified source fits and explicit jack mask.")
    lines=["// Experimental Adder signal approximation. Fixed source and load boundaries.",
           "fun route(x1:real,x2:real,x3:real,x4:real,x5:real,x6:real) {"]
    for i in range(1,7):
        lines += [f"  mem d{i}a;",f"  mem d{i}b;",f"  mem d{i}c;"]
    for i,row in enumerate(rows,1):
        (b2,a2),(b1,a1)=sections(row["fit"],rate)
        x=f"x{i}" if mask[i-1] else "0.0"
        lines += [f"  val u{i} = {x};",
                  f"  val q{i} = {b2[0]:.17e} * u{i} + d{i}a;",
                  f"  d{i}a = {b2[1]:.17e} * u{i} - {a2[1]:.17e} * q{i} + d{i}b;",
                  f"  d{i}b = {b2[2]:.17e} * u{i} - {a2[2]:.17e} * q{i};",
                  f"  val y{i} = {b1[0]:.17e} * q{i} + d{i}c;",
                  f"  d{i}c = {b1[1]:.17e} * q{i} - {a1[1]:.17e} * y{i};"]
    lines += ["  return (y1 + y2 + y3, y4 + y5 + y6);","}",
              "fun process(x:real):real { val (a,b)=route(x,0.0,0.0,0.0,0.0,0.0); return a; }",
              "fun noteOn(note:int, velocity:int, channel:int) {}",
              "fun noteOff(note:int, channel:int) {}",
              "fun controlChange(control:int, value:int, channel:int) {}"]
    return "\n".join(lines)+"\n"
