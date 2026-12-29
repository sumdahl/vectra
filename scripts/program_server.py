"""A program for the tests of servers that Vectra starts. Its first argument says how it behaves. It writes its process ids to the file that
the second one names."""
import json, os, signal, sys, time

how, ids = sys.argv[1], sys.argv[2]


def note_id():
    with open(ids, "a") as f:
        f.write(f"{os.getpid()}\n")


def stay():
    """Ignores the polite signal, and never ends by itself."""
    signal.signal(signal.SIGTERM, signal.SIG_IGN)
    signal.signal(signal.SIGHUP, signal.SIG_IGN)
    while True:
        time.sleep(1)


note_id()
if how in ("stubborn", "children", "daemon-only"):
    signal.signal(signal.SIGTERM, signal.SIG_IGN)
    if os.fork() == 0:
        # A session of its own, and a parent that is gone, as daemons do.
        os.setsid()
        if os.fork() == 0:
            note_id()
            stay()
        os._exit(0)
    if how != "daemon-only" and os.fork() == 0:
        note_id()
        stay()
if how == "facts":
    facts = {"env": sorted(os.environ), "only": os.environ.get("ONLY"), "cwd": os.getcwd(), "args": sys.argv[3:], "fds": sorted(int(f) for f in os.listdir("/proc/self/fd"))}
if how == "deaf":
    stay()
if how == "dies":
    print("it broke", file=sys.stderr)
    sys.exit(7)
if how == "long":
    while True:
        sys.stdout.write("{" + "x" * 1_000_000)
if how == "noisy":
    for n in range(20_000):
        print(f"line {n}", file=sys.stderr)
    print("[INFO] this isn't a message", flush=True)



def old_server():
    """An MCP server that ends when it is asked something before `initialize`, as some do. Its only tool asks the client something first."""
    begun = False
    for line in sys.stdin:
        message = json.loads(line)
        method = message.get("method")
        if not begun and method != "initialize":
            sys.exit(9)
        begun = True
        if "id" not in message:
            continue
        if method == "initialize":
            result = {"protocolVersion": "2025-11-25", "capabilities": {"tools": {}}, "serverInfo": {"name": "old", "version": "1"}}
        elif method == "tools/list":
            result = {"tools": [{"name": "ask", "inputSchema": {"type": "object"}}]}
        else:
            print(json.dumps({"jsonrpc": "2.0", "id": "q1", "method": "sampling/createMessage", "params": {}}), flush=True)
            result = {"content": [{"type": "text", "text": sys.stdin.readline()}]}
        print(json.dumps({"jsonrpc": "2.0", "id": message["id"], "result": result}), flush=True)


if how == "old":
    old_server()
    sys.exit(0)

for line in sys.stdin:
    if how == "silent":
        continue
    message = json.loads(line)
    if "id" not in message:
        continue
    result = facts if how == "facts" else {"got": len(line)}
    print(json.dumps({"jsonrpc": "2.0", "id": message["id"], "result": result}), flush=True)
    if how == "once":
        sys.exit(3)
if how == "stubborn":
    stay()
