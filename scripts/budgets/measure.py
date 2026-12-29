"""What every budget check shares: running Vectra, and judging the numbers.

A check exits with 0 when its budget is met, 1 when it is broken, and 2 when it couldn't measure.
"""
import atexit, json, os, shutil, statistics, subprocess, sys, tempfile, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
APP = Path(os.environ.get("VECTRA_BIN", ROOT / "build/vectra"))


def cannot(reason):
    print(f"NOT MEASURED  {reason}")
    sys.exit(2)


def judge(name, values, limit, unit):
    """Prints the middle and worst value beside the limit. The middle one decides."""
    limit = float(os.environ.get("VECTRA_LIMIT", limit))
    middle, worst = statistics.median(values), max(values)
    ok = middle <= limit
    print(f"{'ok    ' if ok else 'BROKEN'}  {name}: middle {middle:.1f}, worst {worst:.1f}, limit {limit:g} {unit} ({len(values)} runs)")
    return ok


def workspace(requests):
    """Makes a workspace with saved requests, and settings that open it. Returns the settings folder. The user's own aren't used."""
    top = Path(tempfile.mkdtemp(prefix="vectra-budget-"))
    atexit.register(shutil.rmtree, top)
    shop = top / "work/collections/Shop"
    shop.mkdir(parents=True)
    (shop / "collection.toml").write_text('name = "Shop"\n')
    for i in range(requests):
        (shop / f"item-{i}.toml").write_text(f'name = "Item {i}"\nmethod = "GET"\nurl = "https://api.example.com/items/{i}?page=1"\n')
    (top / "vectra").mkdir()
    (top / "vectra/workspace").write_text(str(top / "work"))
    return top


REQUESTS = int(os.environ.get("VECTRA_REQUESTS", 1000))
SETTINGS = workspace(REQUESTS)


def open_window(timeout=10):
    """Starts Vectra and waits for its window. Returns the process and the milliseconds it took."""
    if not APP.exists():
        cannot(f"{APP} doesn't exist. Run scripts/budgets.py, which builds it")
    if not shutil.which("hyprctl") or not os.environ.get("HYPRLAND_INSTANCE_SIGNATURE"):
        cannot("finding the window needs a Hyprland desktop")
    start = time.perf_counter()
    app = subprocess.Popen([APP], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True,
                           env={**os.environ, "VECTRA_STARTUP": "1", "XDG_CONFIG_HOME": str(SETTINGS)})
    while time.perf_counter() - start < timeout:
        if app.poll() is not None:
            cannot(f"Vectra stopped with status {app.returncode}: {app.stderr.read().strip()}")
        windows = subprocess.run(["hyprctl", "clients", "-j"], capture_output=True, text=True).stdout
        if any(w["pid"] == app.pid and w["mapped"] for w in json.loads(windows or "[]")):
            return app, (time.perf_counter() - start) * 1000
        time.sleep(0.002)
    close(app)
    cannot("no window appeared")


def close(app):
    app.terminate()
    try:
        app.wait(5)
    except subprocess.TimeoutExpired:
        app.kill()
        app.wait()
