"""Typing a GraphQL query of 100 KB while a schema with 5,000 types of 20 fields is shown, from the key to the drawn frame."""
import re, subprocess, sys
from measure import ROOT, cannot, judge

run = subprocess.run(["blood", "test", "--release", "--tag", "budget", "-k", "5,000 types", "--show-output"], cwd=ROOT, text=True,
                     capture_output=True)
output = run.stdout + run.stderr
if run.returncode:
    cannot(f"the test failed: {output[-800:]}")
ok = True
for kind, name in (("type", "typing a query with 5,000 types"), ("search", "searching 5,000 types"), ("replace", "replacing the schema")):
    times = [float(n) / 1e6 for n in re.findall(rf"^\W*graphql-{kind}-ns (\d+)", output, re.M)]
    if not times:
        cannot(f"no times for {kind}: {output[-800:]}")
    ok &= judge(name, times, 16, "ms")
sys.exit(not ok)
