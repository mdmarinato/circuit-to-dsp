"""Independent source-table integer oracle for all observed three-lane AVR frames."""
import argparse,json,sys
from collections import Counter
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_digilfo_intake import pinned
from scripts.check_len_digilfo_table_generator import parse as tables
from scripts.check_len_digilfo_avr_frames import run,parse,ELF_SHA
FRAME_SHA="b5676c9e7723ba070a635a7a52f0dab19d86ac86dc4d0766969b74c811fc211e"

def increment_for_cv(cv,table):
    if not 0<=cv<=1227:raise ValueError("Outside original CV clamp")
    i=cv//2
    base=table[i]+(table[i+1]if cv%2 else table[i])
    product=((base<<6)*512)&0xffffffff
    return product//20000

def waves(phase,sine,table):
    if sine:
        i=(phase>>15)&511;t=(phase>>12)&7;out=[]
        for offset in (0,170,341):
            n=(i+offset)&511
            out.append(((8-t)*table[n]+t*table[n+1])//8)
        return tuple(out)
    saw=(phase>>8)&0xffff
    tri=(phase>>7)&0xffff
    if phase&(1<<23):tri=65535-tri
    square=65535 if phase&(1<<23)else 0
    return saw,tri,square

def words(values):return tuple(c|(w>>4)for c,w in zip((0x1000,0x9000,0x1000),values))

def compare(records,table,freq):
    modes=Counter();wordmatch=0;phasewrap=0;premut=0;swapmut=0;idxedge=0;last=None;stable=0;transition=0
    for r in records:
        e,x=r["entry"],r["exit"]
        if last is not None and e["phase"]!=last["phase"]:raise ValueError("Phase continuity differs outside timer ISR")
        after=(e["phase"]+e["increment"])&0xffffffff
        if x["phase"]!=after or x["counter"]!=(e["counter"]+1)&0xffffffff:raise ValueError("Actual phase-before-render state differs")
        want=waves(after,e["sine"],table);w=words(want)
        if tuple(r["words"])!=w or x["led"]!=want[0]:raise ValueError("Actual independent waveform word or LED state mismatch")
        wordmatch+=3;modes[str(e["sine"])]+=1
        if (after&0xffffff)<(e["phase"]&0xffffff):phasewrap+=1
        if e["sine"]and ((after>>15)&511)==511:idxedge+=1
        premut+=sum(a!=b for a,b in zip(r["words"],words(waves(e["phase"],e["sine"],table))))
        swapmut+=sum(a!=b for a,b in zip(r["words"],(w[1],w[0],w[2])))
        # The non-atomic foreground's saved CV change may be observed before
        # the new increment is committed; preserve, do not pretend atomicity.
        cv=e["last_cv"]
        if 0<=cv<=1227 and e["increment"]==increment_for_cv(cv,freq):stable+=1
        else:transition+=1
        last=x
    return {"frames":len(records),"exact_SPI_word_comparisons":wordmatch,"exact_LED_value_comparisons":len(records),
            "mode_frame_counts":dict(modes),"lower_24_bit_phase_wraps":phasewrap,"sine_bin_511_frames":idxedge,
            "preincrement_oracle_word_mismatches":premut,"swapped_channel_oracle_word_mismatches":swapmut,
            "CV_increment_correspondence_frames":stable,"foreground_transition_frames_retained":transition}

def measure(directory,elf,simavr):
    files=pinned(directory);a=tables(files["firmware/DigiLFO/numtables.h"].decode());sine=a["SineTable"];freq=a["FreqMapTable"]
    raw=(ROOT/"database/source-revision-audits/len-digilfo-avr-frames-569.json").read_bytes()
    if sha256(raw).hexdigest()!=FRAME_SHA:raise ValueError("Exact previous frame capture differs")
    prior=json.loads(raw);traces=run(elf,simavr);rows=[]
    for i,trace in enumerate(traces):
        if sha256(trace).hexdigest()!=prior["observations"][i]["raw_trace_sha256"]:raise ValueError("Exact independent emulator replay differs")
        records,_,_=parse(trace);row=compare(records,sine,freq)
        rows.append(dict(row,scenario=i,exact_raw_trace_sha256=sha256(trace).hexdigest()))
    if sum(x["preincrement_oracle_word_mismatches"]for x in rows)==0 or sum(x["swapped_channel_oracle_word_mismatches"]for x in rows)==0:
        raise ValueError("Original waveform mutation did not differ")
    edge=increment_for_cv(1227,freq)
    wrong=freq[:-1]+[freq[0]]
    neg=abs(edge-increment_for_cv(1227,wrong))
    if neg==0:raise ValueError("Wrong frequency table sentinel escaped")
    return {"scope":"actual_DigiLFO_AVR_full_observed_frame_integer_oracle_with_source_tables",
            "exact_ELF_sha256":ELF_SHA,"prior_frame_receipt_sha256":FRAME_SHA,"independent_table_bin_offsets":[0,170,341],
            "source_table_logical_lengths":{"sine":512,"frequency":614},"source_table_physical_lengths":{"sine":len(sine),"frequency":len(freq)},
            "original_max_CV":1227,"max_CV_lookahead_indices":[613,614],"CV0_increment":increment_for_cv(0,freq),"CV1227_increment":edge,
            "wrong_frequency_sentinel_increment_difference":neg,"observations":rows,
            "total_exact_SPI_words":sum(x["exact_SPI_word_comparisons"]for x in rows),
            "total_exact_LED_values":sum(x["exact_LED_value_comparisons"]for x in rows),
            "actual_phase_continuity_and_before_render_verified":True,"original_waveform_full_32_bit_wrap_in_actual_trace_verified":False,
            "actual_physical_DAC_output_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);p.add_argument("--elf",type=Path,required=True);p.add_argument("--simavr",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.elf,a.simavr),sort_keys=True,separators=(",",":"),allow_nan=False))
