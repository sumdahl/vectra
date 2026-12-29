"""Calls gRPC's own test service with vectra-cli. Its address comes from VECTRA_TESTSERVER, so run scripts/test-network.sh."""
import json, os, pathlib, subprocess, sys, tempfile

program = sys.argv[1]
at = json.loads(os.environ["VECTRA_TESTSERVER"])
SERVICE = "grpc.testing.TestService"


def run(*args, stdin="", code=0):
    done = subprocess.run([program, "grpc", *args], input=stdin.encode(), capture_output=True, timeout=30)
    assert done.returncode == code, (args, done.returncode, done.stdout, done.stderr)
    return done.stdout.decode(), done.stderr.decode()


def call(method, data, *more, code=0, server=at["grpc"]):
    return json.loads(run(server, f"{SERVICE}/{method}", "--data", data, "--json", *more, code=code)[0])


# The server tells its methods and types.
listed = run(at["grpc"])[0]
assert f"{SERVICE}/UnaryCall  grpc.testing.SimpleRequest -> grpc.testing.SimpleResponse" in listed, listed
assert f"{SERVICE}/FullDuplexCall  stream " in listed and "grpc.reflection" not in listed, listed
assert json.loads(run(at["grpc"], "--json")[0])["methods"]

# One message each way, and metadata both ways.
answer = call("UnaryCall", '{"responseSize": 3}', "--metadata", "x-grpc-test-echo-initial=hello")
assert answer["status_name"] == "OK" and json.loads(answer["messages"][0]) == {"payload": {"body": "AAAA"}}, answer
assert {"name": "x-grpc-test-echo-initial", "value": "hello"} in answer["headers"], answer
assert json.loads(run(at["grpc"], f"{SERVICE}.EmptyCall")[0]) == {}

# Streams: from the server, to the server, and both.
sizes = '{"responseParameters": [{"size": 1}, {"size": 2}, {"size": 0}]}'
assert len(call("StreamingOutputCall", sizes)["messages"]) == 3
parts = '[{"payload": {"body": "AAAA"}}, {"payload": {"body": "AAA="}}]'
assert json.loads(call("StreamingInputCall", parts)["messages"][0]) == {"aggregatedPayloadSize": 5}
assert len(call("FullDuplexCall", f"[{sizes}, {sizes}]")["messages"]) == 6
large = call("UnaryCall", '{"responseSize": 3000000}')
assert len(large["messages"][0]) > 4_000_000

# Failures are explained, and have their own exit code.
bad = call("UnaryCall", '{"responseStatus": {"code": 5, "message": "not \\u00e9 there\\n100%"}}', code=3)
assert (bad["status"], bad["status_name"], bad["message"]) == (5, "NOT_FOUND", "not \u00e9 there\n100%"), bad
assert call("UnimplementedCall", "{}", code=3)["status_name"] == "UNIMPLEMENTED"
assert "responseSize: This has to be a whole number" in run(at["grpc"], f"{SERVICE}/UnaryCall", "--data", '{"responseSize": "x"}', code=1)[1]
assert "there is no method" in run(at["grpc"], f"{SERVICE}/Nope", code=1)[1]
assert "NOT_FOUND" in run(at["grpc"], "no.Service/Nope", code=1)[1]
slow = '{"responseParameters": [{"size": 1, "intervalUs": 5000000}]}'
out = subprocess.run([program, "grpc", at["grpc"], f"{SERVICE}/StreamingOutputCall", "--data", slow, "--timeout", "500"], capture_output=True, timeout=5)
assert out.returncode in (1, 3) and (b"too long" in out.stderr or b"DEADLINE_EXCEEDED" in out.stderr), out
# This server only speaks HTTP/1.1.
run(at["http"], code=1)
# The test certificate isn't trusted by this computer.
assert "certificate" in run(at["grpcs"], code=1)[1]
assert SERVICE in run(at["grpcs"], "--insecure")[0]
assert "gRPC sets grpc-timeout itself" in run(at["grpc"], "--metadata", "grpc-timeout=1S", code=1)[1]



def agent(flags, *calls):
    """What an AI agent gets from the tool, as (is error, content)."""
    messages = [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "test", "version": "1"}}},
                {"jsonrpc": "2.0", "method": "notifications/initialized"}]
    messages += [{"jsonrpc": "2.0", "id": i + 2, "method": "tools/call", "params": {"name": n, "arguments": a}} for i, (n, a) in enumerate(calls)]
    done = subprocess.run([program, "mcp", *flags], input="".join(json.dumps(m) + "\n" for m in messages).encode(), capture_output=True, timeout=30)
    answers = {m["id"]: m["result"] for m in map(json.loads, done.stdout.splitlines()) if "id" in m}
    return [(r.get("isError", False), r["structuredContent"] if "structuredContent" in r else r["content"][0]["text"]) for r in (answers[i + 2] for i in range(len(calls)))]


tool = {"url": at["grpc"], "method": f"{SERVICE}/UnaryCall"}
((refused, why),) = agent([], ("grpc", {"url": at["grpc"]}))
assert refused and "--allow-send" in why, why
((refused, why),) = agent(["--allow-send", "--allow-host", "example.com"], ("grpc", {"url": at["grpc"]}))
assert refused and "--allow-host" in why, why
host = at["grpc"][len("http://"):]
listed, example, sent, long, rest, smuggled = agent(
    ["--allow-send", "--allow-host", host], ("grpc", {"url": at["grpc"]}), ("grpc", {**tool, "example": True}),
    ("grpc", {**tool, "data": '{"responseSize": 3}', "metadata": {"x-grpc-test-echo-initial": "hi"}}),
    ("grpc", {**tool, "data": '{"responseSize": 30000}'}), ("read_response", {"id": 4, "from": 20000}),
    ("grpc", {**tool, "metadata": {"Host": "example.com"}}))
assert f"{SERVICE}/UnaryCall" in listed[1]["text"] and "responseSize" in example[1]["text"], (listed, example)
assert sent[1]["status_name"] == "OK" and json.loads(sent[1]["text"]) == [{"payload": {"body": "AAAA"}}], sent
assert long[1]["size"] > 40000 and len(long[1]["text"]) == 20000 and long[1]["next"] == 20000 and len(rest[1]["text"]) == 20000, long
assert smuggled[0], smuggled

# A server gives a secret back in every place that it has. gRPC writes a message in an encoding of its own.
with tempfile.TemporaryDirectory() as folder:
    secret = "p\u00e9 \"ss% w/rd"
    saved = pathlib.Path(folder) / "env.json"
    saved.write_text(json.dumps({"name": "Local", "values": [{"key": "token", "value": secret, "type": "secret", "enabled": True}]}))
    subprocess.run([program, "import", folder, str(saved)], check=True, capture_output=True)
    ((_, told),) = agent(["--allow-send", "--workspace", folder], ("grpc", {**tool, "data": json.dumps({"responseStatus": {"code": 5, "message": secret}})}))
    assert told["message"] == "{{token}}" and "rd" not in json.dumps([told["headers"], told["trailers"], told["text"]]), told
    ((refused, why),) = agent(["--allow-send", "--workspace", folder], ("run", {"path": "Shop", "data": "/etc/passwd"}))
    assert refused and "arguments" in why, why

# An example can be sent as it is.
example = run(at["grpc"], f"{SERVICE}/StreamingOutputCall", "--example")[0]
assert "responseParameters" in example
run(at["grpc"], f"{SERVICE}/StreamingOutputCall", "--data", "-", stdin=example, code=3 if '"code": 1' in example else 0)

# A schema from files.
with tempfile.TemporaryDirectory() as folder:
    root = pathlib.Path(folder)
    (root / "a").mkdir()
    (root / "a/types.proto").write_text('syntax = "proto3"; package grpc.testing; message Small { int32 response_size = 2; } message Answer { bytes other = 9; }')
    (root / "a/api.proto").write_text('syntax = "proto3"; package grpc.testing; import "a/types.proto"; service TestService { rpc UnaryCall (Small) returns (Answer); }')
    file = str(root / "a/api.proto")
    given = ["--proto", file, "--proto-root", folder]
    assert "UnaryCall" in run(at["grpc"], *given)[0]
    assert json.loads(run(at["grpc"], f"{SERVICE}/UnaryCall", "--data", '{"response_size": 2}', *given)[0]) == {}
    assert "--proto-root" in run(at["grpc"], "--proto", file, code=1)[1]
    (root / "bad.proto").write_text('syntax = "proto3"; import "../secret.proto";')
    assert "leaves the folder" in run(at["grpc"], "--proto", str(root / "bad.proto"), code=1)[1]
    # A link is followed only inside the folder.
    if os.name == "posix":
        (root / "in").mkdir()
        (root / "in/links.proto").write_text('syntax = "proto3"; import "here.proto";')
        (root / "in/real.proto").write_text('syntax = "proto3";')
        (root / "in/here.proto").symlink_to("real.proto")
        run(at["grpc"], "--proto", str(root / "in/links.proto"))
        (root / "in/here.proto").unlink()
        (root / "in/here.proto").symlink_to("../a/types.proto")
        assert "is a link that leaves the folder" in run(at["grpc"], "--proto", str(root / "in/links.proto"), code=1)[1]
        (root / "in/here.proto").unlink()
        os.mkfifo(root / "in/here.proto")
        assert "can't be read" in run(at["grpc"], "--proto", str(root / "in/links.proto"), code=1)[1]
    # What protoc writes: a set with one file, whose service has one method.
    def field(number, value):
        return bytes([number << 3 | 2, len(value)]) + value
    method = field(1, b"M") + field(2, b".p.A") + field(3, b".p.A")
    (root / "set.binpb").write_bytes(field(1, field(1, b"a.proto") + field(2, b"p") + field(4, field(1, b"A")) + field(6, field(1, b"S") + field(2, method))))
    assert run(at["grpc"], "--descriptors", str(root / "set.binpb"))[0] == "p.S/M  p.A -> p.A\n"
    assert "isn't a descriptor set" in run(at["grpc"], "--descriptors", file, code=1)[1]
print("ok: gRPC methods are listed and called")
