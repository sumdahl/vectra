"""Showing, scrolling and jumping in 10 MB bodies: many JSON records on one line, and one long string.

Frames are drawn by the real renderer into memory, so the time the screen takes to show them isn't included.
"""
import re, subprocess, sys
from measure import ROOT, cannot, judge

run = subprocess.run(["blood", "test", "--release", "--tag", "budget", "-k", "10 MB", "--show-output"], cwd=ROOT, text=True,
                     capture_output=True)
output = run.stdout + run.stderr
ok = True
for body in ("records", "string"):
    def times(kind):
        found = [float(n) / 1e6 for n in re.findall(rf"^\W*{body}-{kind}-ns (\d+)", output, re.M)]
        return found or cannot(f"no {kind} times for {body}: {output[-800:]}")
    ok &= judge(f"10 MB {body}: first screen", times("first"), 500, "ms")
    print(f"        until it is formatted: {times('ready')[0]:.0f} ms")
    for kind, name in (("busy", "frame while it is being prepared"), ("switch", "Pretty to Raw"), ("scroll", "scrolling frame"),
                       ("jump", "jump to the end or start"), ("search", "frame while it is being searched"), ("step", "one step of the search")):
        # Every frame has to be in time, so the worst one decides.
        values = times(kind)
        ok &= judge(f"10 MB {body}: {name}, worst of {len(values)}", [max(values)], 16, "ms")
        print(f"        middle {sorted(values)[len(values) // 2]:.2f} ms")
    print(f"        whole search: {max(times('found')):.0f} ms, with a frame after each step")
for kind, name in (("upload", "handing the largest image to the window"), ("show", "first frame with it")):
    found = [float(n) / 1e6 for n in re.findall(rf"^\W*image-{kind}-ns (\d+)", output, re.M)]
    ok &= judge(name, found or cannot(f"no {kind} time: {output[-800:]}"), 16, "ms")
if run.returncode:
    cannot(f"the test failed: {output[-800:]}")
sys.exit(not ok)
