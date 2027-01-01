"""Separate revision input loading with driven audio buffer and high impedance OTA inputs."""
import itertools
import json
import sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_super_vcas_slider_cv import segment
from scripts.check_bmc054_level_dc import spice
PRIOR=ROOT/"database/source-revision-audits/bmc053-intake-929.json"
PRIOR_SHA="850c891e04b68310c0d566d6048f2b8331df3a861ce3995676191dd40b54c382"
REVISIONS={1:(4700.,10.),2:(100000.,470.)}
FRACTIONS=(0.,.1,.5,.9,1.)
DRIVES=(-5.,.25,5.)
LIMIT=1e-7
PROBES=("audio_w","otaP_plus","otaN_plus")
def reference(rev,f,v):
    feed,shunt=REVISIONS[rev];bottom=100000*f;top=100000-bottom
    branch=(feed+shunt)/2;eff=bottom*branch/(bottom+branch)
    w=v*eff/(top+eff);o=w*shunt/(feed+shunt)
    return [w,o,o]
def deck(rev,f,v):
    feed,shunt=REVISIONS[rev]
    return ["BMC053 revision-specific audio input passive split",f"Vdrive buf 0 {v}",segment("top","buf","audio_w",100000*(1-f)),
            segment("bot","audio_w","0",100000*f),f"RfeedP audio_w otaP_plus {feed}",f"RshuntP otaP_plus 0 {shunt}",
            f"RfeedN audio_w otaN_plus {feed}",f"RshuntN otaN_plus 0 {shunt}",".op",".end"]
def measure():
    raw=PRIOR.read_bytes()
    if sha256(raw).hexdigest()!=PRIOR_SHA:raise ValueError("Revision intake receipt differs")
    rows=[]
    for rev,f,v in itertools.product(REVISIONS,FRACTIONS,DRIVES):
        want=reference(rev,f,v);got=spice(deck(rev,f,v),PROBES);err=max(abs(a-b)for a,b in zip(got,want))
        rows.append({"revision":rev,"electrical_fraction":f,"forced_buffer_v":v,"expected":want,"actual":got,"max_error_v":err,"pass":err<=LIMIT})
    half=[next(r for r in rows if r["revision"]==rev and r["electrical_fraction"]==.5 and r["forced_buffer_v"]==5.)["actual"]for rev in REVISIONS]
    return {"scope":"BMC053_separate_revision_audio_track_split_with_imposed_buffer_and_OTA_high_impedance",
            "revision_receipt_sha256":PRIOR_SHA,"rows":rows,"passes":sum(q["pass"]for q in rows),"limit_v":LIMIT,
            "midpoint_5v_revision1_revision2":half,
            "actual_OTA_input_impedance_and_transconductance_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
