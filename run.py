"""One command: python run.py tests/contracts/01_master-service.pdf [more.pdf ...] [--side buyer|supplier]
   python run.py --all            # every PDF in tests/contracts (max 10)
   --auto-approve                 # skip the human review prompt (tests/demos only)"""
import argparse
import os
from pathlib import Path

from agents import orchestrator

ap = argparse.ArgumentParser()
ap.add_argument("files", nargs="*")
ap.add_argument("--all", action="store_true")
ap.add_argument("--side", choices=["buyer", "supplier"], default="buyer")
ap.add_argument("--auto-approve", action="store_true")
ap.add_argument("--pins", help="pins file, e.g. registry/pins-1.0.0.json (default registry/pins.json)")
ap.add_argument("--out", help="output folder (default outputs/run_<timestamp>)")
a = ap.parse_args()
root = Path(__file__).resolve().parent
files = sorted((root / "tests" / "contracts").glob("*.pdf")) if a.all else [Path(f) for f in a.files]
if a.pins:
    os.environ["REGISTRY_PINS"] = a.pins
orchestrator.run(files, a.side, "approve" if a.auto_approve else None, Path(a.out) if a.out else None)
