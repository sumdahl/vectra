"""Memory and processor use when nothing happens. SPEC.md sets the limit with 1,000 saved requests, which don't exist yet."""
import os, sys, time
from measure import close, judge, open_window

RUNS, SETTLE, WATCH = 3, 2, 4


def private_and_shared_mb(pid):
    for line in open(f"/proc/{pid}/smaps_rollup"):
        if line.startswith("Pss:"):
            return int(line.split()[1]) / 1024


def cpu_seconds(pid):
    fields = open(f"/proc/{pid}/stat").read().rsplit(")", 1)[1].split()
    return (int(fields[11]) + int(fields[12])) / os.sysconf("SC_CLK_TCK")


memory, cpu = [], []
for _ in range(RUNS):
    app, _ = open_window()
    time.sleep(SETTLE)
    before = cpu_seconds(app.pid)
    time.sleep(WATCH)
    cpu.append((cpu_seconds(app.pid) - before) / WATCH * 100)
    memory.append(private_and_shared_mb(app.pid))
    close(app)
results = [judge("idle memory", memory, 150, "MB"), judge("idle processor use", cpu, 1, "% of one core")]
sys.exit(not all(results))
