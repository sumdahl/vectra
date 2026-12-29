#!/usr/bin/env python3
"""Sends files with the real vectra-cli: large ones, ones that nobody allowed, and as an AI agent. scripts/test-network.sh runs this."""
import hashlib, json, os, subprocess, sys, tempfile, time
from pathlib import Path

# Paths in cURL commands have slashes, because a shell takes a backslash away.
cli, http = os.path.abspath(sys.argv[1]), json.loads(os.environ["VECTRA_TESTSERVER"])["http"]
MB = 1 << 20


def run(*args, stdin="", cwd=None):
    done = subprocess.run([cli, *args], input=stdin, capture_output=True, text=True, timeout=60, cwd=cwd)
    return done.returncode, done.stdout, done.stderr


def peak_memory(*args):
    """What the program printed, and the most memory it had, in MB."""
    program = subprocess.Popen([cli, *args], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    out = program.stdout.read()
    if sys.platform == "win32":
        import windows_process
        assert program.wait() == 0, program.stderr.read()
        return out, windows_process.peak_memory(program._handle) / MB
    _, status, usage = os.wait4(program.pid, 0)
    program.returncode = os.waitstatus_to_exitcode(status)
    assert program.returncode == 0, program.stderr.read()
    return out, usage.ru_maxrss / (MB if sys.platform == "darwin" else 1024)


with tempfile.TemporaryDirectory() as top:
    top = Path(os.path.realpath(top))
    large, small, secret = top / "large.bin", top / "work/in/a.png", top / "id_ed25519"
    (top / "work/collections/Shop").mkdir(parents=True)
    small.parent.mkdir()
    small.write_bytes(b"image")
    secret.write_text("s3cret-key")
    block = os.urandom(MB)
    hash = hashlib.sha256()
    with large.open("wb") as f:
        for i in range(100):
            part = i.to_bytes(4, "big") + block[4:]
            f.write(part)
            hash.update(part)

    # 100 MB. The program needs about 20 MB without a file, so it can't have had the whole file once.
    _, before = peak_memory("send", f"{http}/get")
    for command in [f"curl -T {large.as_posix()} {http}/vectra/upload", f"curl -F a=1 -F f=@{large.as_posix()} {http}/vectra/upload",
                    f"curl -L --data-binary @{large.as_posix()} '{http}/redirect-to?status_code=307&url={http}/vectra/upload'"]:
        started = time.monotonic()
        out, memory = peak_memory("send", command)
        got = json.loads(out)["parts"][-1]
        assert got["size"] == 100 * MB and got["sha256"] == hash.hexdigest(), got
        print(f"100 MB in {time.monotonic() - started:.2f} s, with {memory:.0f} MB of memory instead of {before:.0f} MB")
        assert memory < before + 30, memory

    # A workspace that somebody else wrote.
    shop = top / "work/collections/Shop"
    (shop / "collection.toml").write_text('name = "Shop"\n')
    def request(name, path):
        (shop / f"{name}.toml").write_text(f'name = "{name}"\nmethod = "POST"\nurl = "{http}/vectra/upload"\n\n[body]\ntype = "file"\npath = "{path}"\n')
    request("In", "in/a.png")
    request("Out", "../id_ed25519")
    request("Gone", "in/none")
    work = str(top / "work")
    for name in ["In", "Out"]:
        code, out, err = run("send-saved", work, f"Shop/{name}")
        assert code == 1 and "--allow-file" in err and "s3cret" not in out + err, (code, out, err)
    assert str(secret) in run("send-saved", work, "Shop/Out")[2]
    code, out, err = run("send-saved", work, "Shop/In", "--allow-file", "work/in/a.png", "--json", cwd=top)
    assert code == 0 and json.loads(json.loads(out)["text"])["parts"][0]["size"] == 5, (out, err)
    assert run("send-saved", work, "Shop/Out", "--allow-file", str(small))[0] == 1
    assert "doesn't exist" in run("send-saved", work, "Shop/Gone")[2]
    request("Odd", "/none\\u001b[2J")
    assert "\x1b" not in run("send-saved", work, "Shop/Odd")[2]
    (shop / "Odd.toml").unlink()
    code, out, _ = run("run", work, "Shop", "--allow-file", str(small), "--json")
    steps = {s["path"]: s for s in json.loads(out)["steps"]}
    assert code == 4 and steps["Shop/In"]["passed"] and not steps["Shop/Out"]["passed"] and not steps["Shop/Gone"]["passed"], out

    # A command that the user typed names its own files. One from a file or from standard input doesn't.
    typed = f"curl -F f=@{small.as_posix()} {http}/vectra/upload"
    (top / "copied.txt").write_text(typed)
    assert run("send", typed)[0] == 0
    assert run("send", "-", stdin=typed)[0] == 1 and run("send", str(top / "copied.txt"))[0] == 1
    assert run("send", "-", "--allow-file", str(small), stdin=typed)[0] == 0
    assert "doesn't exist" in run("send", f"curl -T {top.as_posix()}/none {http}/vectra/upload")[2]
    assert "regular file" in run("send", f"curl -T {top.as_posix()} {http}/vectra/upload")[2]
    text = run("from-curl", typed)[1]
    assert f'file = "{small.as_posix()}"' in text and run("send", "-", "--allow-file", str(small), stdin=text)[0] == 0

    # An agent, with everything that can be allowed.
    calls = [("send", {"request": f"curl -T {secret.as_posix()} {http}/vectra/upload"}), ("send", {"request": f"curl -T {top.as_posix()}/none {http}/vectra/upload"}),
             ("send", {"request": (shop / "Out.toml").read_text()}), ("send-saved", {"path": "Shop/In"}), ("send-saved", {"path": "Shop/Gone"}), ("run", {"path": "Shop"})]
    hello = {"protocolVersion": "2025-11-25", "capabilities": {}, "clientInfo": {"name": "test", "version": "1"}}
    messages = [{"jsonrpc": "2.0", "id": 0, "method": "initialize", "params": hello}, {"jsonrpc": "2.0", "method": "notifications/initialized"}]
    messages += [{"jsonrpc": "2.0", "id": i + 1, "method": "tools/call", "params": {"name": n, "arguments": a}} for i, (n, a) in enumerate(calls)]
    code, out, _ = run("mcp", "--allow-send", "--allow-scripts", "--workspace", work, stdin="".join(json.dumps(m) + "\n" for m in messages))
    replies = {r["id"]: r["result"] for r in map(json.loads, out.splitlines()) if "id" in r}
    answers = [json.dumps(replies[i + 1]) for i in range(len(calls))]
    assert code == 0 and "s3cret" not in out
    # It is told the same about a file that exists and one that doesn't.
    assert all(replies[i + 1]["isError"] and "only the user" in answers[i] for i in range(5)), answers
    assert len(set(answers[:5])) == 1 and answers[5].count("only the user") >= 3, answers
print("ok: vectra-cli sends files, and only those that the user named")
