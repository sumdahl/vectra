#!/usr/bin/env python3
"""Tests from outside that a program ends with everything it started when Vectra is killed. The arguments are the window's program and `vectra-cli`, which
never starts one.

It starts Vectra's guard as Vectra does, in a process that then kills itself."""
import json, os, subprocess, sys, tempfile, time

if not sys.platform.startswith("linux"):
    print("Programs only run on Linux.")
    sys.exit(0)

vectra = os.path.abspath(sys.argv[1])
server = os.path.join(os.path.dirname(os.path.abspath(__file__)), "program_server.py")
failed = 0


def check(name, passed, detail=""):
    global failed
    print(f"{'ok' if passed else 'FAILED'}  {name}" + ("" if passed else f": {detail}"))
    failed += not passed


def alive(pid):
    try:
        with open(f"/proc/{pid}/stat", "rb") as f:
            return b") Z " not in f.read()
    except OSError:
        return False


def left(ids):
    with open(ids) as f:
        return [p for p in f.read().split() if alive(p)]


def given(program, *arguments, environment=()):
    launch = json.dumps({"program": program, "arguments": list(arguments), "folder": "/", "environment": list(environment)}).encode()
    return str(len(launch)).encode() + b"\n" + launch


def guarded(folder, how, wanted):
    """Vectra's guard with a program, started by a process that stands for Vectra. Returns the ids of both, and the file with those of the program."""
    ids = os.path.join(folder, how)
    open(ids, "w").close()
    parent = os.fork()
    if parent == 0:
        guard = subprocess.Popen([vectra, "--vectra-program-guard"], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, env={}, start_new_session=True)
        guard.stdin.write(given("/usr/bin/env", "python3", server, how, ids, environment=["PATH=" + os.environ["PATH"], "KEY=s3cret"]))
        guard.stdin.flush()
        with open(ids + ".guard", "w") as f:
            f.write(str(guard.pid))
        time.sleep(60)
        os._exit(0)
    until = time.time() + 10
    while len(left(ids)) < wanted and time.time() < until:
        time.sleep(0.05)
    check(f"{how}: the program runs with all that it starts", len(left(ids)) == wanted, left(ids))
    with open(ids + ".guard") as f:
        return parent, int(f.read()), ids


def check_end(name, guard, ids):
    until = time.time() + 10
    while (left(ids) or alive(guard)) and time.time() < until:
        time.sleep(0.05)
    check(name, not left(ids) and not alive(guard), left(ids))


with tempfile.TemporaryDirectory() as folder:
    parent, guard, ids = guarded(folder, "stubborn", 3)
    with open(f"/proc/{guard}/cmdline") as f:
        check("the command line has no part of the program", f.read().split("\0")[1:] == ["--vectra-program-guard", ""])
    os.kill(parent, 9)
    os.waitpid(parent, 0)
    check_end("nothing is left after Vectra was killed", guard, ids)

    # It holds the pipe open, so the guard has to see in another way that Vectra is gone.
    parent, guard, ids = guarded(folder, "holder", 1)
    os.kill(parent, 9)
    os.waitpid(parent, 0)
    check_end("nor when the program keeps the pipe open", guard, ids)

    # As a system does that shuts down. The guard is a child of `parent`, which doesn't take its result, so the id is still its own.
    parent, guard, ids = guarded(folder, "children", 3)
    os.kill(guard, 15)
    check_end("the polite signal to the guard ends the program too", guard, ids)
    os.kill(parent, 9)
    os.waitpid(parent, 0)

    done = subprocess.run([vectra, "--vectra-program-guard"], input=given("/no/such/program"), capture_output=True, env={}, timeout=20)
    check("a program that can't be started says so", done.returncode == 125 and b"couldn't start the program" in done.stderr, done)
    done = subprocess.run([vectra, "--vectra-program-guard"], input=b"5\nabcde", capture_output=True, env={}, timeout=20)
    check("what isn't a program starts nothing", done.returncode == 125, done)

    # Everything that `vectra-cli` can do with a request, with every flag that allows something.
    cli, work, ran = os.path.abspath(sys.argv[2]), os.path.join(folder, "work"), os.path.join(folder, "ran")
    shop = os.path.join(work, "collections/Shop")
    os.makedirs(shop)
    with open(os.path.join(shop, "collection.toml"), "w") as f:
        f.write('name = "Shop"\n')
    saved = f'name = "Run"\nmethod = "MCP"\nurl = ""\n[body]\ntype = "mcp"\ntool = "a"\ncommand = "/usr/bin/touch"\nargs = [{json.dumps(ran)}]\n'
    with open(os.path.join(shop, "Run.toml"), "w") as f:
        f.write(saved)
    clean = {k: v for k, v in os.environ.items() if not k.endswith("_API_KEY")}
    for command in (["send-saved", work, "Shop/Run"], ["run", work, "Shop", "--allow-scripts"]):
        done = subprocess.run([cli, *command], capture_output=True, text=True, timeout=30, env=clean)
        check(f"{command[0]} refuses it", done.returncode != 0 and "only Vectra's window can send" in done.stdout + done.stderr, done)
    calls = [("send-saved", {"path": "Shop/Run"}), ("run", {"path": "Shop"}), ("send", {"request": saved})]
    messages = [{"jsonrpc": "2.0", "id": 0, "method": "initialize", "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "t", "version": "1"}}}, {"jsonrpc": "2.0", "method": "notifications/initialized"}]
    messages += [{"jsonrpc": "2.0", "id": i + 1, "method": "tools/call", "params": {"name": n, "arguments": a}} for i, (n, a) in enumerate(calls)]
    done = subprocess.run([cli, "mcp", "--allow-send", "--allow-scripts", "--workspace", work], input="".join(json.dumps(m) + "\n" for m in messages), capture_output=True, text=True, timeout=30, env=clean)
    answers = {m["id"]: json.dumps(m) for m in map(json.loads, done.stdout.splitlines()) if "id" in m}
    for i, (name, _) in enumerate(calls):
        check(f"the tool {name} refuses it", "only Vectra's window can send" in answers.get(i + 1, ""), answers.get(i + 1))
    check("no program ran", not os.path.exists(ran))

sys.exit(1 if failed else 0)
