"""The sidebar with 5,000 requests that have two examples each, of 2 KB: opening the workspace, folders and requests, scrolling, searching and saving,
from the message to the drawn frame."""
import re, subprocess, sys
from measure import ROOT, cannot, judge

run = subprocess.run(["blood", "test", "--release", "--tag", "budget", "-k", "5,000 requests", "--show-output"], cwd=ROOT, text=True,
                     capture_output=True)
output = run.stdout + run.stderr
if run.returncode:
    cannot(f"the test failed: {output[-800:]}")
ok = True
for kind, name in (("open", "opening 5,000 requests with examples"), ("unfold", "opening folders and requests"), ("scroll", "scrolling them"),
                   ("search", "searching them"), ("save", "changing and saving them"), ("saved", "the frames until that is written")):
    times = [float(n) / 1e6 for n in re.findall(rf"^\W*library-{kind}-ns (\d+)", output, re.M)]
    if not times:
        cannot(f"no times for {kind}: {output[-800:]}")
    # One slow frame is one that people see, so the worst counts and not the middle.
    ok &= judge(f"{name}, the slowest of {len(times)} frames", [max(times)], 16, "ms")
sys.exit(not ok)
