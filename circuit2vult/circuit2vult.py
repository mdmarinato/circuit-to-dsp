#!/usr/bin/env python3
"""
circuit2vult - Main CLI Entry Point
====================================
Convert vector PDF schematics, such as the Korg Monotron Delay schematic,
to Vult DSP code.

Use the measured converter by default. Explicit stages select the experimental pipeline:
  0. triage      - Check for vector geometry and text in the PDF
  1. extract     - Extract geometry and text as raw JSON
  2. components  - Detect components and values
  3. nets        - Reconstruct nets and wires
  4. repair      - Repair and validate connections
  5. spice       - Generate a SPICE netlist
  6. blocks      - Identify functional blocks
  7. vultgen     - Generate Vult code
  8. validate    - Validate Vult against SPICE

Usage:
  circuit2vult.py examples/vector_rc.pdf --out build/rc
  circuit2vult.py monotron_DELAY_sch.pdf --stage extract
  circuit2vult.py --resume build/extract.json
"""

import json
import sys
import subprocess
import argparse
from pathlib import Path
from typing import List, Dict, Any, Optional
from enum import Enum


class Stage(Enum):
    TRIAGE = "triage"
    EXTRACT = "extract"
    COMPONENTS = "components"
    NETS = "nets"
    REPAIR = "repair"
    SPICE = "spice"
    BLOCKS = "blocks"
    VULTGEN = "vultgen"
    VALIDATE = "validate"
    ALL = "all"


STAGE_ORDER = [
    Stage.TRIAGE,
    Stage.EXTRACT,
    Stage.COMPONENTS,
    Stage.NETS,
    Stage.REPAIR,
    Stage.SPICE,
    Stage.BLOCKS,
    Stage.VULTGEN,
    Stage.VALIDATE,
]

STAGE_DESCRIPTIONS = {
    Stage.TRIAGE: "Inspect vector geometry, text and pages",
    Stage.EXTRACT: "Extract geometry and raw text",
    Stage.COMPONENTS: "Detect components and values",
    Stage.NETS: "Reconstruct nets and wires",
    Stage.REPAIR: "Repair and validate connections",
    Stage.SPICE: "Generate a SPICE netlist",
    Stage.BLOCKS: "Identify functional blocks",
    Stage.VULTGEN: "Generate Vult code",
    Stage.VALIDATE: "Validate Vult against SPICE",
}

STAGE_SCRIPTS = {
    Stage.TRIAGE: "triage.py",
    Stage.EXTRACT: "extract.py",
    Stage.COMPONENTS: "components.py",
    Stage.NETS: "nets.py",
    Stage.REPAIR: "repair.py",
    Stage.SPICE: "spice.py",
    Stage.BLOCKS: "blocks.py",
    Stage.VULTGEN: "vultgen/generator.py",
    Stage.VALIDATE: "validate.py",
}

STAGE_INPUTS = {
    Stage.TRIAGE: ["pdf"],
    Stage.EXTRACT: ["pdf"],
    Stage.COMPONENTS: ["extract"],
    Stage.NETS: ["extract", "components"],
    Stage.REPAIR: ["extract", "components", "nets"],
    Stage.SPICE: ["components", "nets"],
    Stage.BLOCKS: ["extract", "components", "nets"],
    Stage.VULTGEN: ["blocks", "components", "nets"],
    Stage.VALIDATE: ["blocks", "vultgen", "spice"],
}

STAGE_OUTPUTS = {
    Stage.TRIAGE: "triage_report.json",
    Stage.EXTRACT: "extract.json",
    Stage.COMPONENTS: "components.json",
    Stage.NETS: "nets.json",
    Stage.REPAIR: "repair_report.json",
    Stage.SPICE: "spice",  # directory
    Stage.BLOCKS: "blocks.json",
    Stage.VULTGEN: "vultgen",  # directory
    Stage.VALIDATE: "vultgen/validation_report.json",
}


class PipelineRunner:
    """Run the full pipeline or individual stages."""
    
    def __init__(self, pdf_path: Path, out_dir: Path, script_dir: Path):
        self.pdf_path = pdf_path
        # Resolve the output path before invoking stage scripts in another directory.
        self.out_dir = out_dir.resolve()
        self.script_dir = script_dir
        self.out_dir.mkdir(parents=True, exist_ok=True)
        
        # Intermediate files use absolute paths under the output directory.
        self.paths = {}
        for stage, fname in STAGE_OUTPUTS.items():
            if fname.endswith("/"):
                self.paths[stage.value] = (out_dir / fname.rstrip("/")).resolve()
                self.paths[fname.rstrip("/")] = (out_dir / fname.rstrip("/")).resolve()
            else:
                self.paths[stage.value] = (out_dir / fname).resolve()
        
        # Keep aliases for compatibility.
        self.paths["extract"] = self.paths.get("extract", out_dir / "extract.json")
        self.paths["components"] = self.paths.get("components", out_dir / "components.json")
        self.paths["nets"] = self.paths.get("nets", out_dir / "nets.json")
        self.paths["repair"] = self.paths.get("repair", out_dir / "repair_report.json")
        self.paths["blocks"] = self.paths.get("blocks", out_dir / "blocks.json")
        self.paths["spice"] = self.paths.get("spice", out_dir / "spice")
        self.paths["vultgen"] = self.paths.get("vultgen", out_dir / "vultgen")
        self.paths["vult"] = self.paths.get("vult", out_dir / "vult")
        
        # Create output subdirectories.
        (out_dir / "spice").mkdir(exist_ok=True)
        (out_dir / "vultgen").mkdir(exist_ok=True)
        (out_dir / "vult").mkdir(exist_ok=True)
    
    def run_stage(self, stage: Stage, extra_args: List[str] = None) -> bool:
        """Run one stage."""
        script_name = STAGE_SCRIPTS[stage]
        script_path = self.script_dir / script_name
        
        if not script_path.exists():
            print(f"ERROR: Script not found: {script_path}")
            return False
        
        print(f"\n{'='*60}")
        print(f"STAGE: {stage.value.upper()} - {STAGE_DESCRIPTIONS[stage]}")
        print(f"{'='*60}")
        
        # Build the command.
        cmd = [sys.executable, str(script_path)]
        
        pdf_abs = self.pdf_path.resolve()
        
        if stage == Stage.TRIAGE:
            cmd.extend([str(pdf_abs), "--json"])
        
        elif stage == Stage.EXTRACT:
            cmd.extend([str(pdf_abs), str(self.paths["extract"])])
        
        elif stage == Stage.COMPONENTS:
            cmd.extend([str(self.paths["extract"]), str(self.paths["components"])])
        
        elif stage == Stage.NETS:
            cmd.extend([
                str(self.paths["extract"]), 
                str(self.paths["components"]), 
                str(self.paths["nets"])
            ])
        
        elif stage == Stage.REPAIR:
            cmd.extend([
                str(self.paths["extract"]),
                str(self.paths["components"]),
                str(self.paths["nets"]),
                str(self.paths["repair"])
            ])
        
        elif stage == Stage.SPICE:
            cmd.extend([
                str(self.paths["components"]),
                str(self.paths["nets"]),
                str(self.paths["spice"] / "circuit.cir")
            ])
        
        elif stage == Stage.BLOCKS:
            cmd.extend([
                str(self.paths["extract"]),
                str(self.paths["components"]),
                str(self.paths["nets"]),
                str(self.paths["blocks"]),
                "--export-dir", str(self.paths["spice"])
            ])
        
        elif stage == Stage.VULTGEN:
            cmd.extend([
                str(self.paths["blocks"]),
                str(self.paths["components"]),
                str(self.paths["nets"]),
                "--out-dir", str(self.paths["vultgen"]),
                "--sr", "48000"
            ])
        
        elif stage == Stage.VALIDATE:
            cmd.extend([
                str(self.paths["blocks"]),
                str(self.paths["vultgen"]),
                "--spice-dir", str(self.paths["spice"]),
                "--sr", "48000"
            ])
        
        # Append additional arguments.
        if extra_args:
            cmd.extend(extra_args)
        
        print(f"Command: {' '.join(cmd)}")
        print(f"Working directory: {self.script_dir}")
        
        # Run the stage.
        try:
            result = subprocess.run(
                cmd, 
                cwd=self.script_dir,
                capture_output=True, 
                text=True, 
                timeout=300
            )
            
            if result.stdout:
                print(result.stdout)
            if result.stderr:
                print(result.stderr, file=sys.stderr)
            
            success = result.returncode == 0
            if success:
                print(f"[OK] Stage {stage.value} completed")
            else:
                print(f"[FAIL] Stage {stage.value} exited with code {result.returncode}")
            
            return success
            
        except subprocess.TimeoutExpired:
            print(f"[FAIL] Stage {stage.value} timed out after 5 minutes")
            return False
        except Exception as e:
            print(f"[FAIL] Stage {stage.value}: {e}")
            return False
    
    def run_pipeline(self, start_stage: Stage = Stage.TRIAGE, 
                     end_stage: Stage = Stage.VALIDATE,
                     skip_failed: bool = False) -> bool:
        """Run all stages in the requested range."""
        start_idx = STAGE_ORDER.index(start_stage)
        end_idx = STAGE_ORDER.index(end_stage)
        
        print(f"\n{'#'*60}")
        print(f"Circuit2DSP conversion pipeline")
        print(f"PDF: {self.pdf_path}")
        print(f"Output: {self.out_dir}")
        print(f"Stages: {start_stage.value} -> {end_stage.value}")
        print(f"{'#'*60}")
        
        all_success = True
        
        for i in range(start_idx, end_idx + 1):
            stage = STAGE_ORDER[i]
            
            # Check that the required inputs exist.
            inputs_ok = True
            for inp in STAGE_INPUTS[stage]:
                if inp == "pdf":
                    if not self.pdf_path.exists():
                        print(f"  ERROR: PDF not found: {self.pdf_path}")
                        inputs_ok = False
                elif inp in ["vult_dir", "spice_dir"]:
                    if not self.paths[inp].exists():
                        print(f"  ERROR: Directory not found: {self.paths[inp]}")
                        inputs_ok = False
                else:
                    if not self.paths[inp].exists():
                        print(f"  ERROR: Input not found: {self.paths[inp]}")
                        inputs_ok = False
            
            if not inputs_ok:
                all_success = False
                if skip_failed:
                    print(f"  Skipping {stage.value} because required inputs are missing")
                    continue
                else:
                    print(f"  Missing prerequisites for {stage.value}")
                    return False
            
            success = self.run_stage(stage)
            
            if not success:
                all_success = False
                if not skip_failed:
                    print(f"\nPipeline stopped at {stage.value}")
                    return False
                else:
                    print(f"  Continuing after stage failure...")
        
        print(f"\n{'#'*60}")
        if all_success:
            print(f"PIPELINE COMPLETED")
            print(f"Results in: {self.out_dir}")
            print(f"  Vult code: {self.paths['vult']}")
            print(f"  SPICE: {self.paths['spice']}")
        else:
            print(f"PIPELINE COMPLETED WITH FAILURES")
        print(f"{'#'*60}")
        
        return all_success


def create_argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="circuit2vult - PDF Schematic to Vult DSP Converter",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Measure a supported circuit before exporting
  python circuit2vult.py schematic.pdf --out build/filter
  
  # Extract geometry and detect components
  python circuit2vult.py schematic.pdf --stage extract --stage components --out build/
  
  # Resume from an intermediate stage
  python circuit2vult.py --resume build/extract.json --out build/
  
  # Generate Vult from previously identified blocks
  python circuit2vult.py schematic.pdf --stage vultgen --out build/
        """
    )
    
    parser.add_argument("pdf", nargs="?", help="KiCad schematic, XML netlist, PDF, passive scan or text netlist")
    parser.add_argument("--opamp", type=float, nargs=2, metavar=("GAIN", "GBW_HZ"),
                        help="Use one dominant pole per op-amp with DC gain (V/V) and gain-bandwidth (Hz)")
    parser.add_argument("--wdf", action="store_true",
                        help="Also verify and export a standalone C++17 wave digital filter")
    parser.add_argument("--wdf-header", type=Path, metavar="PATH",
                        help="Add a cross-check with the pinned chowdsp_wdf single header (implies --wdf)")
    mna = parser.add_mutually_exclusive_group()
    mna.add_argument("--mna-audit", action="store_true",
                     help="Require the bounded passive R/C text MNA cross-audit before export")
    mna.add_argument("--mna-audit-rlc", action="store_true",
                     help="Require the separate bounded inductive R/L/C text MNA cross-audit before export")
    mna.add_argument("--mna-kernel-rlc", action="store_true",
                     help="Export the separate bounded series RLC MNA candidate only after both product and native gates")
    mna.add_argument("--signed-sallen-key", action="store_true",
                     help="Export a separate ideal Sallen-Key precision correction after strict per-input gates")
    mna.add_argument("--sallen-two-word", choices=("direct","signed"),
                     help="Explicit high-Q two-word correction, subject to strict per-input gates")
    parser.add_argument("--reference", type=Path, help="Check every value and pin against a KiCad design or text netlist (required for scans)")
    parser.add_argument("--require-complete-source", action="store_true",
                        help="Publish only when the exact original native or authored text source has a verified full-source graph; does not certify physical hardware")
    parser.add_argument("--attenuator-input", metavar="JACK",
                        help="Select an exact input jack for the verified two-jack KiCad attenuator")
    parser.add_argument("--output-load-ohms", type=int, metavar="OHMS",
                        help="Apply an explicit 1000–100000000 ohm output load to that attenuator")
    parser.add_argument("--out", "-o", help="New or empty export directory (default: build/<input stem>)")
    parser.add_argument("--stage", "-s", action="append", choices=[s.value for s in Stage],
                        help="Run experimental stages instead of automatic conversion. Repeat for multiple stages.")
    parser.add_argument("--start", choices=[s.value for s in STAGE_ORDER],
                        help="First stage of the range")
    parser.add_argument("--end", choices=[s.value for s in STAGE_ORDER],
                        help="Last stage of the range")
    parser.add_argument("--resume", help="Resume from an intermediate JSON file")
    parser.add_argument("--skip-failed", action="store_true", 
                        help="Continue when a stage fails")
    parser.add_argument("--list-stages", action="store_true",
                        help="List available stages and exit")
    parser.add_argument("--verbose", "-v", action="store_true",
                        help="Verbose output")
    
    return parser


def main():
    parser = create_argument_parser()
    args = parser.parse_args()
    
    if args.list_stages:
        print("Available stages:")
        for stage in STAGE_ORDER:
            print(f"  {stage.value:12} - {STAGE_DESCRIPTIONS[stage]}")
        return 0
    
    if not (args.resume or args.stage or args.start or args.end):
        if not args.pdf:
            parser.error("Supply a KiCad design, PDF, passive scan or netlist.")
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
        from circuit2vult.automatic import run
        path = Path(args.pdf)
        return run(path, Path(args.out) if args.out else Path("build") / path.stem,
                   args.reference, opamp=args.opamp, wdf=args.wdf, wdf_header=args.wdf_header,
                   attenuator_input=args.attenuator_input, output_load_ohms=args.output_load_ohms,
                   mna_audit=args.mna_audit, mna_audit_rlc=args.mna_audit_rlc,
                   mna_kernel_rlc=args.mna_kernel_rlc, signed_sallen_key=args.signed_sallen_key, sallen_two_word=args.sallen_two_word,
                   require_complete_source=args.require_complete_source)

    if args.require_complete_source:
        parser.error("--require-complete-source requires automatic conversion.")
    if args.attenuator_input is not None or args.output_load_ohms is not None:
        parser.error("Attenuator options require automatic conversion.")
    if args.opamp:
        parser.error("--opamp requires automatic conversion.")
    if args.wdf or args.wdf_header:
        parser.error("WDF export requires automatic conversion.")
    if args.reference:
        parser.error("--reference requires automatic conversion.")
    if args.mna_audit:
        parser.error("--mna-audit requires automatic conversion.")
    if args.mna_audit_rlc:
        parser.error("--mna-audit-rlc requires automatic conversion.")
    if args.mna_kernel_rlc:
        parser.error("--mna-kernel-rlc requires automatic conversion.")
    if args.signed_sallen_key:
        parser.error("--signed-sallen-key requires automatic conversion.")
    if args.sallen_two_word is not None:
        parser.error("--sallen-two-word requires automatic conversion.")
    if args.stage and "all" in args.stage:
        if len(args.stage) != 1:
            parser.error("Use --stage all on its own.")
        args.stage = None
    args.out = args.out or "build"

    # Locate the stage scripts.
    script_dir = Path(__file__).parent
    
    # Resume from an intermediate file.
    if args.resume:
        resume_path = Path(args.resume)
        if not resume_path.exists():
            print(f"ERROR: Resume file not found: {resume_path}")
            return 1
        
        # Infer the stage from the filename.
        stage_map = {
            "triage": Stage.TRIAGE,
            "extract": Stage.EXTRACT,
            "components": Stage.COMPONENTS,
            "nets": Stage.NETS,
            "repair": Stage.REPAIR,
            "blocks": Stage.BLOCKS,
        }
        
        resume_stage = Stage.TRIAGE
        for key, stage in stage_map.items():
            if key in resume_path.name:
                resume_stage = stage
                break
        
        # Use the default schematic in the current directory.
        pdf_path = Path("monotron_DELAY_sch.pdf")
        if not pdf_path.exists():
            print("ERROR: Place monotron_DELAY_sch.pdf in the working directory to resume.")
            return 1
        
        out_dir = Path(args.out)
        runner = PipelineRunner(pdf_path, out_dir, script_dir)
        return 0 if runner.run_pipeline(start_stage=resume_stage, skip_failed=args.skip_failed) else 1
    
    # A fresh run requires a schematic PDF.
    if not args.pdf:
        print("ERROR: Supply a schematic PDF or use --resume.")
        parser.print_help()
        return 1
    
    pdf_path = Path(args.pdf)
    if not pdf_path.exists():
        print(f"ERROR: PDF not found: {pdf_path}")
        return 1
    
    out_dir = Path(args.out)
    runner = PipelineRunner(pdf_path, out_dir, script_dir)
    
    # Select the requested stages.
    if args.stage:
        stages = [Stage(s) for s in args.stage]
        # Run the selected stages individually.
        all_ok = True
        for stage in stages:
            if not runner.run_stage(stage):
                all_ok = False
                if not args.skip_failed:
                    break
        return 0 if all_ok else 1
    
    elif args.start or args.end:
        start = Stage(args.start) if args.start else Stage.TRIAGE
        end = Stage(args.end) if args.end else Stage.VALIDATE
        if STAGE_ORDER.index(start) > STAGE_ORDER.index(end):
            parser.error("--end must not precede --start.")
        return 0 if runner.run_pipeline(start, end, args.skip_failed) else 1
    
    else:
        # Full pipeline
        return 0 if runner.run_pipeline(skip_failed=args.skip_failed) else 1


if __name__ == "__main__":
    sys.exit(main())
