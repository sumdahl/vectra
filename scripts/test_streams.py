#!/usr/bin/env python3
"""Follows event streams and gRPC streams with vectra-cli, as a shell and as an AI agent would. scripts/test-network.sh runs this."""
import json, os, subprocess, sys, tempfile, time
from pathlib import Path

cli, at = sys.argv[1], json.loads(os.environ["VECTRA_TESTSERVER"])
http, streams = at["http"], at["streams"]
SERVICE = "grpc.testing.TestService"


def run(*args, stdin="", code=0):
    done = subprocess.run([cli, *args], input=stdin, capture_output=True, text=True, timeout=40)
    assert done.returncode == code, (args, done.returncode, done.stdout[-2000:], done.stderr[-2000:])
    return done.stdout, done.stderr


def agent(flags, *calls):
    messages = [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "test", "version": "1"}}},
                {"jsonrpc": "2.0", "method": "notifications/initialized"}]
    messages += [{"jsonrpc": "2.0", "id": i + 2, "method": "tools/call", "params": {"name": n, "arguments": a}} for i, (n, a) in enumerate(calls)]
    out, err = run("mcp", *flags, stdin="".join(json.dumps(m) + "\n" for m in messages))
    answers = {m["id"]: m["result"] for m in map(json.loads, out.splitlines()) if "id" in m}
    for i in range(len(calls)):
        assert not answers[i + 2].get("isError"), answers[i + 2]
    return out + err, [answers[i + 2]["structuredContent"] for i in range(len(calls))]


def timed(least, most, *args, code=0):
    since = time.monotonic()
    result = run(*args, code=code)
    took = time.monotonic() - since
    assert least <= took < most, (args, took)
    return result


# A stream that ends is printed as it came. One without end stops at a number of events, or at a time.
out, err = run("send", f"{http}/vectra/events?count=2")
assert out.count("event: tick") == 2 and "note" not in err, (out, err)
out, err = timed(0, 5, "send", "--count", "3", f"{http}/vectra/events?count=0")
assert out.endswith('id: 3\ndata: {"n": 3,\ndata: "pad": ""}\n\n') and "after 3 events" in err, (out, err)
out, err = timed(0.9, 5, "send", "--seconds", "1", "--json", f"{http}/vectra/events?count=0&every=300")
got = json.loads(out)
assert got["status"] == 200 and 1 <= got["text"].count("event: tick") <= 4 and "time limit" in got["notes"][0], got
# What arrived before a break is printed, and the exit code tells about the break.
for path, whole in [("cut", "data: one\n\ndata: two\n\n"), ("broken", "data: one\n\n")]:
    out, err = run("send", f"{http}/vectra/events/{path}", code=1)
    assert out == whole and "broke off" in err, (out, err)
# Another response still has only the request's own time limit.
timed(0.2, 5, "send", "--seconds", "20", f"curl -m 0.3 {http}/delay/5", code=1)

# gRPC: a number of messages, a time limit, an endless, a cut and a broken stream.
many = json.dumps({"responseParameters": [{"size": 1}] * 5})
out, err = run("grpc", at["grpc"], f"{SERVICE}/StreamingOutputCall", "--data", many, "--count", "2")
assert out.count('"payload"') == 2 and "after 2 messages" in err, (out, err)
slow = json.dumps({"responseParameters": [{"size": 1}, {"size": 1, "intervalUs": 60_000_000}]})
out, err = timed(0.9, 5, "grpc", at["grpc"], f"{SERVICE}/StreamingOutputCall", "--data", slow, "--timeout", "1000", "--json")
got = json.loads(out)
assert len(got["messages"]) == 1 and got["status"] is None and "time limit" in got["stopped"] and not got["broken"], got
with tempfile.TemporaryDirectory() as folder:
    proto = Path(folder, "streams.proto")
    calls = "".join(f"rpc {n}(Item) returns (stream Item); " for n in ["Endless", "Cut", "Broken"])
    proto.write_text(f'syntax = "proto3"; package vectra.test; message Item {{ string text = 1; }} service Streams {{ {calls} }}')
    call = lambda name, *more, code=0: json.loads(timed(0, 10, "grpc", streams, f"vectra.test.Streams/{name}", "--proto", str(proto), "--json", *more, code=code)[0])
    assert len(call("Endless")["messages"]) == 1000
    for name in ["Cut", "Broken"]:
        got = call(name, code=1)
        assert [json.loads(m) for m in got["messages"]] == [{"text": "one"}] and got["broken"] and "broke off" in got["stopped"], got

# An agent has the same limits, and never sees a secret that a server spreads over two events.
SECRET = 's3cr3t-é/"value'
with tempfile.TemporaryDirectory() as folder:
    env = Path(folder, "env.json")
    env.write_text(json.dumps({"name": "Local", "values": [{"key": "secret", "value": SECRET, "type": "secret", "enabled": True}]}))
    run("import", folder, str(env))
    shop = Path(folder, "collections", "Shop")
    shop.mkdir(parents=True)
    Path(shop, "collection.toml").write_text('name = "Shop"\norder = ["Key.toml", "Login.toml"]\n')
    Path(shop, "Key.toml").write_text(f'name = "Key"\nurl = "{http}/vectra/events/split"\nheaders = [{{ name = "Authorization", value = "Bearer {{{{secret}}}}" }}]\n')
    # The token is new, so nothing in the workspace has it. The stream stays open, and the token has to be known before it ends.
    Path(shop, "Login.toml").write_text(f"""name = "Login"
url = "{http}/vectra/events/split?open=1"

[auth]
type = "oauth2"
grant = "client-credentials"
token_url = "{http}/vectra/oauth/token"
client_id = "vectra app"
client_secret = "s:e+c%ret"
scope = "streams"
""")
    everything, got = agent(
        ["--allow-send", "--allow-secret-host", http, "--workspace", folder], ("send-saved", {"path": "Shop/Key", "environment": "Local"}), ("send-saved", {"path": "Shop/Login", "seconds": 1}),
        ("send", {"request": f"{http}/vectra/events?count=0", "count": 4}),
        ("grpc", {"url": at["grpc"], "method": f"{SERVICE}/StreamingOutputCall", "data": slow, "seconds": 1}))
    for one in got[:2]:
        text = one["response"]["text"]
        assert text.count("[hidden: it has a part of {{") == 2 and "data: end" in text, one
    for half in [SECRET[:7], SECRET[7:], json.dumps(SECRET[7:])[1:-1]]:
        assert half not in everything, half
    assert "time limit" in got[1]["response"]["notes"][0], got[1]
    # What a shell shows isn't hidden: the token is the one that the agent didn't get.
    raw = run("send-saved", folder, "Shop/Login", "--seconds", "1")[0]
    delta = [json.loads(line[6:])["delta"] for line in raw.splitlines() if line.startswith("data: {")]
    assert len(delta) == 2 and len(delta[0]) > 5 and '"delta"' not in got[1]["response"]["text"], (raw, got[1])
    assert got[2]["response"]["text"].count("event: tick") == 4 and "after 4 events" in got[2]["response"]["notes"][0], got[2]
    assert "time limit" in got[3]["stopped"] and len(json.loads(got[3]["text"])) == 1, got[3]
print("streams: ok")
