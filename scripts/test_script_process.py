#!/usr/bin/env python3
"""Looks at the process that runs a script from outside: what it gets, and that it never outlives Vectra. scripts/test-network.sh runs this."""
import json, os, signal, subprocess, sys, tempfile, time
from pathlib import Path

if sys.platform == "win32":
    import windows_process

cli, http = sys.argv[1], json.loads(os.environ["VECTRA_TESTSERVER"])["http"]
STUCK = "Array(4294967295).join('x')"  # No function of the script engine can interrupt this.


def children(pid):
    if sys.platform == "win32":
        return windows_process.children(pid)
    found = subprocess.run(["pgrep", "-P", str(pid)], capture_output=True, text=True).stdout
    return [int(line) for line in found.split()]


def is_running(pid):
    if sys.platform == "win32":
        return pid.is_running()
    state = subprocess.run(["ps", "-o", "stat=", "-p", str(pid)], capture_output=True, text=True).stdout.strip()
    return state != "" and not state.startswith("Z")


def wait_for(what, seconds=3):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if found := what():
            return found
        time.sleep(0.005)
    raise AssertionError("nothing happened in time")


def start(top, **options):
    """Starts the run, and waits until its script is stuck. On Windows the script's process comes as an object, not as its id."""
    vectra = subprocess.Popen([cli, "run", top, "Shop", "--allow-scripts", "--json", "--var", "key=s3cret"], stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, text=True, env={**os.environ, "VECTRA_PROBE": "s3cret"}, **options)
    script = wait_for(lambda: children(vectra.pid))[0]
    if sys.platform == "win32":
        script = windows_process.Process(script)
    time.sleep(0.2)
    return vectra, script


def look_on_windows(vectra, script, bait):
    arguments, folder, environment = script.start_values()
    assert arguments.endswith(" --vectra-script-process") and "s3cret" not in arguments, arguments
    system = os.environ["SystemRoot"].lower() + "\\"
    assert folder.lower().startswith(system), folder
    assert environment.decode("utf-16-le").strip("\0") == "", environment
    assert script.integrity() == 0
    # Vectra itself has the bait, so looking for it works.
    assert bait.lower() in [f.lower() for f in windows_process.Process(vectra.pid).files()]
    # Its two pipes, the closed error stream, its working folder, and what Windows opens in every process for random numbers.
    files, own = script.files(), ("pipe", "\\Device\\Null", "\\Device\\CNG", "\\Device\\KsecDD")
    assert files.count("pipe") == 2 and all(f in own or f.lower().startswith(system) for f in files), files


with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as top:
    shop = Path(top) / "collections/Shop"
    shop.mkdir(parents=True)
    (shop / "collection.toml").write_text('name = "Shop"\norder = ["First.toml", "Second.toml"]\n')
    for name, script in [("First", STUCK), ("Second", "pm.test('runs', () => {})")]:
        (shop / f"{name}.toml").write_text(f'name = "{name}"\nmethod = "GET"\nurl = "{http}/get"\n[scripts]\npre_request = "{script}"\n')

    if sys.platform == "win32":
        # A file that Vectra gets from its parent and could pass on.
        bait = os.path.realpath(Path(top) / "bait.txt")
        with open(bait, "w") as file:
            handle = windows_process.inheritable(file)
            vectra, script = start(top, startupinfo=subprocess.STARTUPINFO(lpAttributeList={"handle_list": [handle]}))
        look_on_windows(vectra, script, bait)
    else:
        vectra, script = start(top)
    if sys.platform == "linux":
        proc = Path(f"/proc/{script}")
        assert (proc / "environ").read_bytes() == b""
        assert (proc / "cmdline").read_bytes().split(b"\0")[1:] == [b"--vectra-script-process", b""]
        files = {int(f.name): os.readlink(f) for f in (proc / "fd").iterdir()}
        assert sorted(files) == [0, 1, 2] and files[0].startswith("pipe:") and files[1].startswith("pipe:") and files[2] == "/dev/null", files
        assert os.readlink(proc / "cwd") == "/"
    if sys.platform == "win32":
        script.end(windows_process.ACCESS_VIOLATION)  # How a real crash ends a process.
    else:
        os.kill(script, signal.SIGSEGV)
    out, err = vectra.communicate(timeout=20)
    first, second = json.loads(out)["steps"]
    assert "crashed with signal 11" in json.dumps(first) and not first["passed"], (out, err)
    assert second["passed"] and second["tests"][0]["passed"], out

    # On Windows SIGTERM means TerminateProcess, which nothing can catch. Ctrl+C can't be sent to one group of processes there, Ctrl+Break can.
    if sys.platform == "win32":
        ways, options = (signal.SIGTERM, signal.CTRL_BREAK_EVENT), {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP}
    else:
        ways, options = (signal.SIGKILL, signal.SIGTERM, signal.SIGINT), {}
    for how in ways:
        vectra, script = start(top, **options)
        vectra.send_signal(how)
        vectra.wait(timeout=5)
        wait_for(lambda: not is_running(script), 1)
print("ok: a script's process gets nothing of Vectra's, and ends with it")
