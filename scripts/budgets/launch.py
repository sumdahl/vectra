"""Launch to the first frame. A Wayland window appears when it has drawn its first frame."""
import sys
from measure import close, judge, open_window

RUNS = 10
outside, inside = [], []
for _ in range(RUNS):
    app, ms = open_window()
    close(app)
    outside.append(ms)
    inside += [float(line.split()[1]) for line in app.stderr.read().splitlines() if line.startswith("startup-ms ")]
ok = judge("launch to first frame", outside, 300, "ms")
if len(inside) != RUNS:
    print("BROKEN  Vectra didn't report its own startup time")
    ok = False
else:
    print(f"        of which before opening the window: {sorted(inside)[RUNS // 2]:.1f} ms")
sys.exit(not ok)
