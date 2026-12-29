"""Typing in a 1 MB body while Vectra keeps unsaved tabs for after a crash, and closing right after that."""
import os, re, subprocess, sys
from measure import ROOT, cannot, judge

run = subprocess.run(["blood", "test", "--release", "--tag", "budget", "-k", "unsaved tabs", "--show-output"], cwd=ROOT, text=True,
                     capture_output=True, env={**os.environ, "TMPDIR": str(ROOT / "build")})  # /tmp is often in memory.
output = run.stdout + run.stderr
if run.returncode:
    cannot(f"the test failed: {output[-800:]}")
ok = True
for key, name, limit in (("type", "typing in 1 MB while unsaved tabs are kept", 16), ("keep", "the key at which they are handed to the disk's thread", 16),
                         ("close", "closing while they are being written", 1000)):
    times = [float(n) / 1e6 for n in re.findall(rf"^\W*{key}-ns (\d+)", output, re.M)]
    if not times:
        cannot(f"no times for {key}: {output[-800:]}")
    ok &= judge(name, times, limit, "ms")
sys.exit(not ok)
