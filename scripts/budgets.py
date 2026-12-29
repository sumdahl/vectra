#!/usr/bin/env python3
"""Checks Vectra's speed and memory budgets from SPEC.md.

    scripts/budgets.py                 every budget
    scripts/budgets.py launch idle     only these

Exits with 1 when a budget is broken, and with 2 when one couldn't be measured. VECTRA_LIMIT replaces every limit, to
prove that a check can fail: VECTRA_LIMIT=0 scripts/budgets.py launch
"""
import subprocess, sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent
checks = {p.stem: p for p in sorted((root / "scripts/budgets").glob("*.py")) if p.stem != "measure"}
wanted = sys.argv[1:] or list(checks)
if unknown := set(wanted) - set(checks):
    sys.exit(f"unknown budget: {', '.join(unknown)}. Use {', '.join(checks)}")
(root / "build").mkdir(exist_ok=True)
subprocess.run(["blood", "build", "vectra_app.main", "--release", "-o", "build/vectra"], cwd=root, check=True,
               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
# One at a time: running them together would change the numbers.
codes = [subprocess.run([sys.executable, checks[name]]).returncode for name in wanted]
sys.exit(1 if 1 in codes else max(codes))
