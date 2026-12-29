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
    # What protoc writes: a set with one file, whose service has one method.
    def field(number, value):
        return bytes([number << 3 | 2, len(value)]) + value
    method = field(1, b"M") + field(2, b".p.A") + field(3, b".p.A")
    (root / "set.binpb").write_bytes(field(1, field(1, b"a.proto") + field(2, b"p") + field(4, field(1, b"A")) + field(6, field(1, b"S") + field(2, method))))
    assert run(at["grpc"], "--descriptors", str(root / "set.binpb"))[0] == "p.S/M  p.A -> p.A\n"
    assert "isn't a descriptor set" in run(at["grpc"], "--descriptors", file, code=1)[1]
print("ok: gRPC methods are listed and called")
