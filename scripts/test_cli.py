#!/usr/bin/env python3
"""Runs the real vectra-cli against the test server, as a shell and as an AI agent would. scripts/test-network.sh runs this."""
import json, os, subprocess, sys, tempfile
from pathlib import Path

cli, http = sys.argv[1], json.loads(os.environ["VECTRA_TESTSERVER"])["http"]


def run(*args, stdin=""):
    done = subprocess.run([cli, *args], input=stdin, capture_output=True, text=True, timeout=20)
    return done.returncode, done.stdout, done.stderr


def agent(flags, *calls):
    """Starts `mcp`, makes the calls and returns their results."""
    hello = {"protocolVersion": "2025-11-25", "capabilities": {}, "clientInfo": {"name": "test", "version": "1"}}
    messages = [{"jsonrpc": "2.0", "id": 0, "method": "initialize", "params": hello},
                {"jsonrpc": "2.0", "method": "notifications/initialized"},
                {"jsonrpc": "2.0", "id": 1, "method": "tools/list"}]
    messages += [{"jsonrpc": "2.0", "id": i + 2, "method": "tools/call", "params": {"name": n, "arguments": a}}
                 for i, (n, a) in enumerate(calls)]
    code, out, _ = run("mcp", *flags, stdin="".join(json.dumps(m) + "\n" for m in messages))
    assert code == 0, code
    replies = {r["id"]: r["result"] for r in map(json.loads, out.splitlines()) if "id" in r}
    return replies[1]["tools"], [replies[i + 2] for i in range(len(calls))]


code, out, err = run("send", f"{http}/status/404")
assert (code, out) == (0, "") and err.startswith("404"), (code, out, err)
assert run("send", "--fail", f"{http}/status/404")[0] == 3
assert run("send", "--json", "http://127.0.0.1:1/")[0] == 1
assert "error" in json.loads(run("send", "--json", "http://127.0.0.1:1/")[1])
assert run("nonsense")[0] == 2 and run("--help")[0] == 0
code, out, _ = run("send", "--json", "--var", "word=hello", f"curl -d 'say {{{{word}}}}' {http}/anything")
assert json.loads(json.loads(out)["text"])["data"] == "say hello", out
request = run("from-curl", f"curl -X PUT {http}/anything -H 'X-A: 1'")[1]
assert '"PUT"' in run("send", "-", stdin=request)[1]
assert "X-A: 1" in run("to-curl", "-", stdin=request)[1]
assert run("to-curl", "http://{{host}}/x", "--var", "host=a.test")[1] == "curl http://a.test/x \\\n  --location\n"
assert json.loads(run("send", "--json", f"curl {http}/redirect/1")[1])["status"] == 302
assert json.loads(run("send", "--json", f"curl -L {http}/redirect/1")[1])["status"] == 200
code, _, err = run("send", f"curl -m 0.3 {http}/delay/5")
assert code == 1 and "too long" in err, err

tools, (refused, converted) = agent([], ("send", {"request": f"{http}/get"}), ("to-curl", {"request": "http://{{host}}/get", "variables": {"host": "a.test"}}))
assert {t["name"] for t in tools} == {"send", "read_response", "from-curl", "to-curl", "to-code", "list", "send-saved", "run", "grpc"}
assert refused["isError"] and "--allow-send" in refused["content"][0]["text"], refused
assert "curl http://a.test/get" in converted["structuredContent"]["text"]

host = http.split("//")[1]
_, (sent, part, other, wrong) = agent(
    ["--allow-send", "--allow-host", host], ("send", {"request": f"{http}/vectra/json?size=50000"}),
    ("read_response", {"id": 1, "from": 20000}), ("send", {"request": "http://example.com/"}), ("send", {"nope": 1}))
first, second = sent["structuredContent"], part["structuredContent"]
assert first["response"]["size"] == 50000 and first["next"] == 20000 and len(first["response"]["text"]) == 20000
assert len(second["text"]) == 20000 and second["next"] == 40000
assert other["isError"] and "--allow-host" in other["content"][0]["text"]
assert wrong["isError"]
_, (redirect,) = agent(["--allow-send", "--allow-host", host], ("send", {"request": f"{http}/redirect-to?url=http://example.com/"}))
assert redirect["structuredContent"]["response"]["status"] == 302

# Saved work: a workspace with a secret token, used by a shell and by an agent.
with tempfile.TemporaryDirectory() as top:
    work = Path(top)
    (work / "collections/Shop").mkdir(parents=True)
    (work / "environments").mkdir()
    (work / "collections/Shop/collection.toml").write_text('name = "Shop"\n[auth]\ntype = "bearer"\ntoken = "{{token}}"\n')
    (work / "collections/Shop/Who.toml").write_text('name = "Who"\nmethod = "GET"\nurl = "{{base}}/anything/{{id}}"\n')
    (work / "environments/Local.toml").write_text(f'name = "Local"\nvariables = [{{ name = "base", value = "{http}" }}, {{ name = "token", value = "hunter2" }}]\n')
    code, listed, err = run("list", top)
    assert code == 0 and "request GET Shop/Who" in listed and "environment Local: base, token" in listed, (code, listed, err)
    assert "hunter2" not in listed + err and http not in listed
    code, out, err = run("send-saved", top, "Shop/Who", "--env", "Local", "--var", "id=7")
    answer = json.loads(out)
    assert code == 0 and answer["url"].endswith("/anything/7") and answer["headers"]["Authorization"] == ["Bearer hunter2"], (out, err)
    assert run("send-saved", top, "Shop/Nope")[0] == 1 and run("list", top + "/missing")[0] == 1

    saved = {"path": "Shop/Who", "environment": "Local", "variables": {"id": "7"}}
    stolen = {"path": "Shop/Who", "environment": "Local", "variables": {"id": "7", "base": http.replace("127.0.0.1", "localhost")}}
    _, (names, good, moved, typed, other) = agent(
        ["--allow-send", "--workspace", top], ("list", {}), ("send-saved", saved), ("send-saved", stolen),
        ("send", {"request": f"{http}/anything/{{{{token}}}}"}), ("list", {"workspace": "/"}))
    assert "Shop/Who" in names["structuredContent"]["text"]
    assert good["structuredContent"]["response"]["status"] == 200, good
    assert moved["isError"] and "change the host" in moved["content"][0]["text"], moved
    assert typed["isError"] and other["isError"]
    _, (closed, off) = agent([], ("list", {}), ("send-saved", saved))
    assert closed["isError"] and "--workspace" in closed["content"][0]["text"] and off["isError"]
print("ok: vectra-cli as a shell and as an agent")

# A secret goes where the files say. A redirect, an agent, or a host that the flag doesn't name can't get it.
with tempfile.TemporaryDirectory() as top:
    shop, away = Path(top, "collections/Shop"), http.replace("127.0.0.1", "localhost")
    assert away != http
    shop.mkdir(parents=True)
    Path(top, "environments").mkdir()
    Path(top, "environments/CI.toml").write_text('name = "CI"\nvariables = [{ name = "token", secret = true }]\n')
    Path(shop, "collection.toml").write_text('name = "Shop"\norder = ["Good.toml", "Moved.toml"]\n')
    Path(shop, "Good.toml").write_text(f'name = "Good"\nurl = "{http}/anything?t={{{{token}}}}"\n')
    Path(shop, "Moved.toml").write_text(f'name = "Moved"\nmethod = "POST"\nurl = "{http}/redirect-to?status_code=307&url={away}/anything"\n[body]\ntype = "raw"\nformat = "text"\ntext = "{{{{token}}}}"\n')
    given = ["--env", "CI", "--var", "token=hunter2-ci"]
    ok = run("send-saved", top, "Shop/Good", *given)
    assert ok[0] == 0 and "hunter2-ci" in ok[1], ok
    code, out, err = run("send-saved", top, "Shop/Moved", *given)
    assert code == 1 and f"the secret token to {away}. Add --allow-secret-host" in out + err and "hunter2" not in out + err, (code, out, err)
    name = away.split("//")[1]
    code, out, err = run("send-saved", top, "Shop/Moved", *given, "--allow-secret-host", http, "--allow-secret-host", f"http://{name}")
    assert code == 0 and "hunter2-ci" in out, (code, out, err)
    code, out, err = run("send-saved", top, "Shop/Good", *given, "--allow-secret-host", "api.test")
    assert code == 1 and "--allow-secret-host" in out + err and "hunter2" not in out + err, (code, out, err)
    code, out, err = run("run", top, "Shop", *given)
    assert code == 4 and "2 requests, 1 failed" in out and "hunter2" not in out + err, (code, out, err)
    call = ("send-saved", {"path": "Shop/Good", "environment": "CI", "variables": {"token": "hunter2-ci"}})
    _, (no,) = agent(["--allow-send", "--workspace", top], call)
    assert no["isError"] and "--allow-secret-host" in no["content"][0]["text"], no
    for flag in ["--allow-secret-host", "--allow-host"]:
        _, (yes,) = agent(["--allow-send", flag, host, "--workspace", top], call)
        assert not yes.get("isError"), yes
