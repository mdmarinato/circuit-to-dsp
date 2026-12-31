"""Ideal two-bus interpretation of Harald's pinned 710A passive multiple PDF.

All ten jacks are represented as observable terminals, not a mono effect.
The source/load resistances are test boundaries, not components in the drawing.
"""
from hashlib import sha256

SOURCE_SHA256 = "17b6cd3ccc8596d77c869f182475cfa4ff60fe3d8489e0c8d5cf325f3104cb02"
BUS_X = (108.277, 173.016)
TAP_Y = (71.977, 111.547, 151.117, 190.672, 230.242)


def audit_source_pdf(data):
    """Verify the exact drawing and the vector evidence underlying its reviewed contacts."""
    if sha256(data).hexdigest() != SOURCE_SHA256:
        raise ValueError("Expected the pinned 710A schematic PDF bytes.")
    import fitz
    with fitz.open(stream=data, filetype="pdf") as doc:
        if len(doc) != 1:
            raise ValueError("Expected a single-page source drawing.")
        segments = [(tuple(item[1]), tuple(item[2])) for drawing in doc[0].get_drawings()
                    for item in drawing["items"] if item[0] == "l"]

    def near(a, b):
        return max(abs(x-y) for x,y in zip(a,b)) < .08

    def require(a,b):
        if not any((near(a,x) and near(b,y)) or (near(a,y) and near(b,x))
                   for x,y in segments):
            raise ValueError(f"Missing expected source vector segment: {a} to {b}.")

    for x in BUS_X:
        for low, high in zip(TAP_Y, TAP_Y[1:]):
            require((x,low),(x,high))
        for y in TAP_Y:
            tip=x-7.199
            require((tip,y),(x,y))  # pin 1 to its bus
            require((tip-1.725,y+5.476),(tip+1.723,y+8.925))
            require((tip-1.725,y+8.925),(tip+1.723,y+5.476))  # explicit pin 2 NC cross
            require((tip,y+14.386),(tip,y+17.984))
            require((tip,y+17.984),(tip,y+21.585))
            require((tip-3.601,y+21.585),(tip+3.598,y+21.585))  # pin 3 ground
    return {"scope":"reviewed_pdf_contact_graph_only","source_sha256":SOURCE_SHA256,
            "components":10,"numbered_contacts":30,"connected_contact_count":20,
            "explicit_no_connect_count":10,
            "connected_groups":[[f"Con_{i}.1" for i in range(1,6)],
                                [f"Con_{i}.1" for i in range(6,11)],
                                [f"Con_{i}.3" for i in range(1,11)]],
            "explicit_no_connects":[f"Con_{i}.2" for i in range(1,11)],
            "nonphysical_markers":["PWR_FLAG on ground"],
            "physical_fidelity":"not_run","native_cad_verified":False}


def ideal_multiple_source(drivers, source_ohms, loads):
    """Fixed, explicit two-driver (one per bus), ten-observation Vult model."""
    if (not isinstance(drivers,(list,tuple)) or len(drivers)!=2 or
            any(type(x) is not int for x in drivers) or
            drivers[0] not in range(1,6) or drivers[1] not in range(6,11)):
        raise ValueError("Declare exactly one driver on each independent bus.")
    if (not isinstance(source_ohms,(list,tuple)) or len(source_ohms)!=2 or
            any(type(x) is not int or not 1 <= x <= 1_000_000 for x in source_ohms)):
        raise ValueError("Declare finite positive external source resistances.")
    if (not isinstance(loads,(list,tuple)) or len(loads)!=10 or
            any(x is not None and (type(x) is not int or not 1000 <= x <= 100_000_000) for x in loads)
            or any(loads[i-1] is not None for i in drivers)):
        raise ValueError("Declare every external load or open contact; driven ports have no extra load.")
    factors=[]
    for k,ports in enumerate((range(1,6),range(6,11))):
        factors.append(1/(1+source_ohms[k]*sum(1/loads[i-1] for i in ports if loads[i-1] is not None)))
    inputs=",".join(f"x{i}:real" for i in range(1,11))
    return f"""
// 710A passive multiple, ideal wires; external source/load configuration.
fun route({inputs}) {{
  val a = {factors[0]:.17e} * x{drivers[0]};
  val b = {factors[1]:.17e} * x{drivers[1]};
  return (a,a,a,a,a,b,b,b,b,b);
}}
fun process(x:real):real {{ val (a,b,c,d,e,f,g,h,i,j)=route(x,x,x,x,x,x,x,x,x,x); return a; }}
fun noteOn(note:int, velocity:int, channel:int) {{}}
fun noteOff(note:int, channel:int) {{}}
fun controlChange(control:int, value:int, channel:int) {{}}
"""


def selectable_multiple_source(source_ohms, loads):
    """One Vult callback covering the already reviewed driver-position family.

    Each candidate driver removes its own load; host must validate two
    explicit integer driver positions before calling the generated function.
    """
    if (not isinstance(loads,(list,tuple)) or len(loads)!=10 or
            any(x is not None and (type(x) is not int or not 1000 <= x <= 100_000_000) for x in loads)):
        raise ValueError("Declare each nominal external load or open contact.")
    # Reuse the validated fixed builder's boundary checks.
    ideal_multiple_source((1,6),source_ohms,tuple(None if i in (1,6) else x for i,x in enumerate(loads,1)))
    choices=[]
    for side,ports in enumerate((range(1,6),range(6,11))):
        select=("driverA","driverB")[side]
        expressions=[]
        for driver in ports:
            factor=1/(1+source_ohms[side]*sum(1/loads[i-1] for i in ports if i!=driver and loads[i-1] is not None))
            expressions.append(f"if {select} == {driver} then {factor:.17e} * x{driver} else")
        choices.append(" ".join(expressions)+" 0.0")
    inputs=",".join(f"x{i}:real" for i in range(1,11))
    return f"""
// 710A selectable ideal passive multiple, host checks driver positions.
fun route({inputs},driverA:int,driverB:int) {{
  val a = {choices[0]};
  val b = {choices[1]};
  return (a,a,a,a,a,b,b,b,b,b);
}}
fun process(x:real):real {{ val (a,b,c,d,e,f,g,h,i,j)=route(x,x,x,x,x,x,x,x,x,x,1,6); return a; }}
fun noteOn(note:int, velocity:int, channel:int) {{}}
fun noteOff(note:int, channel:int) {{}}
fun controlChange(control:int, value:int, channel:int) {{}}
"""
