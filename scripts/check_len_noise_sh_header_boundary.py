"""Conditional same-number header role mapping; never assert physical mating."""
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_noise_sh_intake import pinned
from scripts.check_len_noise_sh_wire_graph import measure as graph
from scripts.check_len_noise_sh_board_partition import board

def identify(parts,contacts,nets):
    ids={};header={"J9":{},"J10":{}}
    for i,p in enumerate(parts):
        for r in p["pins"]:
            key=r["reference"],r["pin"]
            if key in ids and ids[key]!=i:raise ValueError("Repeated package pin disagreement")
            ids[key]=i
            if r["reference"]in header:header[r["reference"]][r["pin"]]=r["pin_name"]
    if header["J9"]!=header["J10"] or set(header["J9"])!={str(i)for i in range(1,25)} or len(set(header["J9"].values()))!=24:
        raise ValueError("Header name/number candidate not identical and complete")
    def labels(i):return sorted({x["name"]for x in parts[i]["labels"]})
    rows=[]
    for jack in ("J5","J6","J7","J8"):
        j=ids[(jack,"T")]
        sh=[pin for pin in header["J9"] if ids[("J9",pin)]==j]
        bh=[pin for pin in header["J9"] if contacts[("J9",pin)]==contacts[(jack,"T")]]
        if len(sh)!=1 or len(bh)!=1:raise ValueError("Jack tip lacks sole source or board header role")
        rows.append({"jack_tip":jack+".T","source_header_pin":sh[0],"guide_header_pin":bh[0],
             "conditional_source_back_role":labels(ids[("J10",sh[0])]),
             "conditional_guide_back_role":labels(ids[("J10",bh[0])])})
    pot=[]
    for ref in ("RV7","RV8"):
        for pin in ("1","2","3"):
            h=[p for p in header["J9"]if ids[("J9",p)]==ids[(ref,pin)]]
            if len(h)!=1:raise ValueError("Pot pin lacks literal sole header role")
            if contacts[(ref,pin)]!=contacts[("J9",h[0])]:raise ValueError("Pot contact disagreement with placement guide")
            back=parts[ids[("J10",h[0])]]
            pot.append({"pot":ref,"pin":pin,"header_pin":h[0],"conditional_back_labels":labels(ids[("J10",h[0])]),
                        "back_explicit_no_connect":back["kind"]=="explicit_no_connect"})
    return {"same_literal_header_number_name_pairs":header["J9"],"jack_roles":rows,"control_pot_roles":pot}

def measure(directory):
    files=pinned(directory);g=graph(directory)["graph"];_,nets,contacts,_=board(files["Noise-SH.kicad_pcb"])
    obs=identify(g["pin_partitions"],contacts,nets)
    return {"scope":"conditional_same_number_named_header_boundary_not_physical_mating",
            "manufacturer_product_page":"https://www.delptronics.com/module-construction-set.php",
            "manufacturer_control_connection_guide":"https://www.delptronics.com/documents/MCS-Control-Connections.pdf",
            "manufacturer_control_connection_guide_access":"verification_page_no_document_obtained",
            "manufacturer_planning_templates":"https://www.delptronics.com/documents/MCS-Circuit-Planning-Templates.pdf",
            "manufacturer_template_observed_component_board_widths_HP":[8,10],
            "exact_author_external_4HP_mating_and_control_board_verified":False,
            "conditional_mapping":obs,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory),sort_keys=True,separators=(",",":"),allow_nan=False))
