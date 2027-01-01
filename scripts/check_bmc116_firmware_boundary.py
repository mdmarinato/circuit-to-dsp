"""Original author acquisition route and timing discriminator, not firmware."""
import argparse
import json
import sys
from fractions import Fraction
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc116_intake import pinned
ORDER_SHA="cccc2fed16ccb0b191b7e9601c07ea96512fd905271280033b3f462263f9d8f4"
def timing_rows():
    rows=[]
    for hz in (Fraction(5,2),Fraction(25)):
        for window in (Fraction(65,1000),Fraction(1)):
            half=Fraction(1,2)/hz
            rows.append({"author_endpoint_hz":float(hz),"author_timed_window_s":float(window),"nominal_half_period_s":float(half),
                         "window_shorter_than_one_high_half_period":window<half,
                         "end_behavior":"unknown_without_original_firmware"})
    return rows
def measure(directory):
    p=Path(directory);src=pinned(p)
    order=p/"howtoorder.html"
    if order.is_symlink()or not order.is_file()or sha256(order.read_bytes()).hexdigest()!=ORDER_SHA:raise ValueError("Author route source differs")
    t=order.read_text(errors="strict")
    for phrase in ("outside the USA","program your own PICs","email you the code","PCBs"):
        if phrase not in t:raise ValueError("Acquisition route wording differs")
    if b"mailto:Michael@Bartonmusicalcircuits.com"not in src["index.html"]:raise ValueError("Original author contact differs")
    return {"scope":"BMC116_author_firmware_route_and_unresolved_timed_pulse_boundary",
        "author_order_page_url":"https://www.bartonmusicalcircuits.com/howtoorder.html","author_order_page_sha256":ORDER_SHA,
        "product_page":"https://www.bartonmusicalcircuits.com/vcburst/index.html",
        "author_describes_code_email_as_part_of_international_PCB_arrangement":True,
        "separate_code_availability_confirmed":False,"permission_to_redistribute_confirmed":False,
        "original_BMC116_program_obtained":False,"original_configuration_and_revision_obtained":False,
        "timing_discriminators":timing_rows(),"actual_firmware_replayed":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
