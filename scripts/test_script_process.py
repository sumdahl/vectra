#!/usr/bin/env python3
"""Looks at the process that runs a script from outside: what it gets, and that it never outlives Vectra. scripts/test-network.sh runs this."""
import json, os, signal, subprocess, sys, tempfile, time
from pathlib import Path

cli, http = sys.argv[1], json.loads(os.environ["VECTRA_TESTSERVER"])["http"]
STUCK = "Array(4294967295).join('x')"  # No function of the script engine can interrupt this.


def children(pid):
    found = subprocess.run(["pgrep", "-P", str(pid)], capture_output=True, text=True).stdout
    return [int(line) for line in found.split()]


def is_running(pid):
    state = subprocess.run(["ps", "-o", "stat=", "-p", str(pid)], capture_output=True, text=True).stdout.strip()
    return state != "" and not state.startswith("Z")


def wait_for(what, seconds=3):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if found := what():
            return found
        time.sleep(0.005)
    raise AssertionError("nothing happened in time")


def start(top):
    """Starts the run, and waits until its script is stuck."""
    vectra = subprocess.Popen([cli, "run", top, "Shop", "--allow-scripts", "--json", "--var", "key=s3cret"], stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, text=True, env={**os.environ, "VECTRA_PROBE": "s3cret"})
    script = wait_for(lambda: children(vectra.pid))[0]
    time.sleep(0.2)
    return vectra, script


with tempfile.TemporaryDirectory() as top:
    shop = Path(top) / "collections/Shop"
    shop.mkdir(parents=True)
    (shop / "collection.toml").write_text('name = "Shop"\norder = ["First.toml", "Second.toml"]\n')
    for name, script in [("First", STUCK), ("Second", "pm.test('runs', () => {})")]:
        (shop / f"{name}.toml").write_text(f'name = "{name}"\nmethod = "GET"\nurl = "{http}/get"\n[scripts]\npre_request = "{script}"\n')

    vectra, script = start(top)
    if sys.platform == "linux":
        proc = Path(f"/proc/{script}")
        assert (proc / "environ").read_bytes() == b""
        assert (proc / "cmdline").read_bytes().split(b"\0")[1:] == [b"--vectra-script-process", b""]
        files = {int(f.name): os.readlink(f) for f in (proc / "fd").iterdir()}
        assert sorted(files) == [0, 1, 2] and files[0].startswith("pipe:") and files[1].startswith("pipe:") and files[2] == "/dev/null", files
        assert os.readlink(proc / "cwd") == "/"
    os.kill(script, signal.SIGSEGV)
    out, err = vectra.communicate(timeout=20)
    first, second = json.loads(out)["steps"]
    assert "crashed with signal 11" in json.dumps(first) and not first["passed"], (out, err)
    assert second["passed"] and second["tests"][0]["passed"], out

    for how in (signal.SIGKILL, signal.SIGTERM, signal.SIGINT):
        vectra, script = start(top)
        vectra.send_signal(how)
        vectra.wait(timeout=5)
        wait_for(lambda: not is_running(script), 1)
print("ok: a script's process gets nothing of Vectra's, and ends with it")
