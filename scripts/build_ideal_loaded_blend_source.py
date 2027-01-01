"""Source-only original generic ideal-blend ZIP, bound to the observed host receipt."""
import argparse,io,json,sys,zipfile
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from circuit2dsp.loaded_blend_profile import PROFILE_ID,VULT_SOURCE
TARGET=ROOT/"web/ideal-loaded-blend-source.zip"
RECEIPT=ROOT/"database/source-revision-audits/ideal-loaded-blend-profile-659.json"
RECEIPT_SHA="46da86248690457a744a8ae16414dbb4b4ee7305073d4340e655f9cbc57b5117"

README="""# Generic ideal loaded blend — source only

This original Vult kernel is a bounded mathematical voltage transfer,
not a complete BMC062 device, physical simulation or DAW plug-in.
It has four independent signal inputs, two electrical blend controls
and two independent output observations. Use route(l1,r1,l2,r2,f1,f2)
with finite input values within [-1,1] and fractions within [0,1].
The process(x) entry is a mono mathematical demonstration only;
it does not expose the four-input route or constitute a plug-in.
Fixed nominal ideal assumptions: zero source impedance, 100k output
load, nominal 100k grounded-wiper and input/summing resistances,
220k second-stage feedback. The output may exceed unity for combined
unit inputs; no hidden gain normalization or clipping is performed.

The exact generic source compiled and ran in JS and C++ in the
attached numerical receipt. No manufacturer drawing, vendor model,
source recording, firmware, compiled binary or physical qualification
is contained here. Retain all separately measured candidate-model
and physical refusals when applying this educational signal boundary.
"""

def members(receipt=None):
    b=RECEIPT.read_bytes()if receipt is None else receipt
    if sha256(b).hexdigest()!=RECEIPT_SHA:raise ValueError("Exact host receipt differs")
    r=json.loads(b);source=VULT_SOURCE.encode()
    if r["profile_id"]!=PROFILE_ID or r["source_sha256"]!=sha256(source).hexdigest() or r["pass"]is not True or r["whole_circuit_DSP_qualified"]is not False:
        raise ValueError("Original bounded host proof differs")
    items={"Circuit.vult":source,"README.md":README.encode(),"verification.json":b}
    manifest={"profile_id":PROFILE_ID,"scope":"original_generic_ideal_source_only",
              "source_sha256":sha256(source).hexdigest(),"host_receipt_sha256":RECEIPT_SHA,
              "members":{k:{"bytes":len(v),"sha256":sha256(v).hexdigest()}for k,v in items.items()},
              "compiled_binary_included":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
    items["manifest.json"]=(json.dumps(manifest,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()
    return items

def build(receipt=None):
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,"w",compression=zipfile.ZIP_STORED)as z:
        for name,data in sorted(members(receipt).items()):
            info=zipfile.ZipInfo(name,date_time=(1980,1,1,0,0,0))
            info.create_system=3
            info.external_attr=(0o100644<<16)
            z.writestr(info,data)
    return buf.getvalue()

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--check",action="store_true");a=p.parse_args();data=build()
    if a.check:
        if TARGET.read_bytes()!=data:raise ValueError("Source archive differs")
    else:TARGET.write_bytes(data)
    print("Exact original generic source ZIP verified.")
