"""Bounded feedback-polarity evidence on color schematic rasters; never a DSP model."""

import numpy as np


def _triangles(red, cv2):
    contours, _ = cv2.findContours(red.astype(np.uint8), cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    if len(contours)>5000:
        return []
    candidates=[]
    for contour in contours:
        x,y,w,h=cv2.boundingRect(contour)
        if not 32<=h<=120 or not .4<w/h<.72:
            continue
        if not .32<abs(cv2.contourArea(contour))/(w*h)<.61:
            continue
        corners=cv2.approxPolyDP(cv2.convexHull(contour),.085*h,True).reshape(-1,2)
        if len(corners)!=3:
            continue
        left,other,tip=sorted(corners.tolist())
        if abs(left[0]-other[0])>w*.22 or abs(tip[1]-(y+h*.5))>h*.18:
            continue
        if abs(left[1]-other[1])<h*.8:
            continue
        candidates.append((x,y,w,h))
    return candidates


def _center_run(ink,lo,hi,y,radius):
    # Use the longest direct horizontal stem near the anticipated ordinate.
    results=[]
    for row in range(y-radius,y+radius+1):
        span=ink[row,lo:hi]
        positions=np.flatnonzero(span)
        if len(positions):
            runs=np.split(positions,np.flatnonzero(np.diff(positions)>1)+1)
            results.extend((len(run),-abs(row-y),row) for run in runs)
    if not results or max(results)[0]<5:
        return None
    return max(results)[2]


def _glyph(ink,x,row,h):
    left=x+max(3,round(h*.07))
    right=x+max(11,round(h*.23))
    radius=round(h*.11)
    region=ink[row-radius:row+radius+1,left:right]
    length=np.count_nonzero(region,axis=1)
    # The sign sits beside a stem, not on either sloped triangle edge.
    mid=radius
    if len(region)!=2*radius+1 or max(length[mid-2:mid+3],default=0)<5:
        return None
    line=max(range(mid-2,mid+3),key=lambda n:length[n])
    filled=np.flatnonzero(region[line])
    if len(filled)<5 or np.max(np.diff(filled),initial=0)>2:
        return None
    center=int(round(np.median(filled)))
    if center<2 or center>region.shape[1]-3:
        return None
    above=region[max(0,line-4):line-1,center-1:center+2].any(axis=1).sum()
    below=region[line+2:line+5,center-1:center+2].any(axis=1).sum()
    if above>=2 and below>=2:
        return "noninverting"
    if min(above,below)==0 and max(above,below)<=1:
        return "inverting"
    return None


def audit_feedback(image):
    """Find one color-separated amplifier loop; absent/ambiguous evidence is None."""
    import cv2
    from scripts.raster_wire_paths import OrthogonalTrace
    from scripts.review_raster_rc import check_span

    if min(image.size)<120 or max(image.size)>2100:
        return None
    rgb=np.asarray(image.convert("RGB"),dtype=np.int16)
    r,g,b=np.moveaxis(rgb,2,0)
    red=(r-g>20)&(r-b>20)
    green=(g-r>23)&(g-b>23)
    ink=np.asarray(image.convert("L"))<203
    if green.sum()<80:
        return None
    boxes=_triangles(red,cv2)
    if len(boxes)!=1:
        return None
    x,y,w,h=boxes[0]
    if x < h or x+3*h>=image.width or y<h or y+3*h>=image.height:
        return None
    # The red pin stubs are measured separately from the green external wiring.
    rows=[_center_run(red,x-round(.25*h),x-4,y+round(h*d),5) for d in (.18,.79)]
    outrow=_center_run(green,x+w+21,x+w+40,y+h//2,5)
    if None in rows or outrow is None or rows[1]-rows[0]<h*.4:
        return None
    signs=[_glyph(ink,x,row,h) for row in rows]
    if set(signs)!={"inverting","noninverting"}:
        return None
    left=x-round(h*.39); right=x+w+round(h*.5)
    anchors=dict(zip(signs,[(left,row) for row in rows]))
    # Color identifies wiring; allow a dark antialias seam only near colored
    # evidence. Never bridge entirely white gaps or enter the red symbol.
    near=cv2.dilate(green.astype(np.uint8),np.ones((5,5),np.uint8)).astype(bool)
    wires=ink & near
    bounds=(max(0,x-3*h),max(0,y-3*h),min(image.width,x+4*h),min(image.height,y+4*h))
    trace=OrthogonalTrace(wires,bounds,[],detect_dots=True)
    # A multi-pixel stroke can enter a pixel row just beside the red stem.
    # Only test original ink rows; never alter the wire mask to span a gap.
    valid={}
    samples={(side,delta):(px,py+delta) for side,(px,py) in anchors.items()
             for delta in (-1,0,1) if wires[py+delta,px]}
    for dy in (0,-1,1):
        start=(right,outrow+dy)
        if not wires[start[1],start[0]]:
            continue
        for key,path in trace.paths(start,True,samples).items():
            side=key[0]
            try:
                for a,z in zip(path,path[1:]):
                    check_span(wires,a,z,side)
            except ValueError:
                continue
            valid.setdefault(side,path)
    if len(valid)!=1:
        return None
    side,path=next(iter(valid.items()))
    return {"status":"return_path_only","return_input":side,"path":path,
            "contacts":{"output":path[0],**{k:list(v) for k,v in anchors.items()},side:path[-1]},
            "symbol_bounds":[x,y,x+w,y+h]}
