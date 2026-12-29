"""Typing in 1 MB of JSON, on many lines and on one: from the key to the drawn frame, with colours and mistakes up to date."""
import re, subprocess, sys
from measure import ROOT, cannot, judge

run = subprocess.run(["blood", "test", "--release", "--tag", "budget", "-k", "1 MB", "--show-output"], cwd=ROOT, text=True,
                     capture_output=True)
output = run.stdout + run.stderr
if run.returncode:
    cannot(f"the test failed: {output[-800:]}")
ok = True
for body, name in (("lines", "many lines"), ("line", "one line")):
    times = [float(n) / 1e6 for n in re.findall(rf"^\W*{body}-type-ns (\d+)", output, re.M)]
    if not times:
        cannot(f"no times for {body}: {output[-800:]}")
    ok &= judge(f"typing in 1 MB on {name}", times, 16, "ms")
sys.exit(not ok)
