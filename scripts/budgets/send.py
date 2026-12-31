"""What Vectra adds to a request compared with curl, both against the test server, with a new connection each time."""
import json, os, re, subprocess, sys, tempfile
from measure import ROOT, cannot, judge

RUNS = 200
with tempfile.TemporaryDirectory() as folder:
    subprocess.run(["go", "build", "-o", f"{folder}/server", "."], cwd=ROOT / "testserver", check=True)
    server = subprocess.Popen([f"{folder}/server"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    try:
        line = server.stdout.readline()
        url = json.loads(line)["http"] + "/get"
        curl = [float(subprocess.run(["curl", "-s", "-o", "/dev/null", "-w", "%{time_total}", url],
                                     capture_output=True, text=True, check=True).stdout) * 1000 for _ in range(RUNS)]
        run = subprocess.run(["blood", "test", "--release", "--tag", "budget", "-k", "time from Send", "--show-output"], cwd=ROOT, text=True,
                             capture_output=True, env={**os.environ, "VECTRA_TESTSERVER": line, "VECTRA_RUNS": str(RUNS)})
        times = [float(n) / 1e6 for n in re.findall(r"send-ns (\d+)", run.stdout + run.stderr)]
        if len(times) != RUNS:
            cannot(f"Vectra's sends weren't timed: {(run.stdout + run.stderr)[-500:]}")
    finally:
        server.stdin.close()
        server.wait(5)
curl.sort()
usual = curl[len(curl) // 2]
print(f"        curl alone: middle {usual:.1f} ms")
sys.exit(not judge("added to a request, from Send to the result in the window", [t - usual for t in times], 5, "ms"))
