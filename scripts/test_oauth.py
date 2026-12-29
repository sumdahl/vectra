#!/usr/bin/env python3
"""Runs vectra-cli with OAuth 2.0 against the test server's authorization server. scripts/test-network.sh runs this."""
import json, os, subprocess, sys, tempfile, urllib.request
from pathlib import Path

cli, http = sys.argv[1], json.loads(os.environ["VECTRA_TESTSERVER"])["http"]
SECRET = "s:e+c%ret"


def run(*args, stdin=""):
    done = subprocess.run([cli, *args], input=stdin, capture_output=True, text=True, timeout=30)
    return done.returncode, done.stdout, done.stderr


def request(scope, grant="client-credentials", secret="{{secret}}", path="/vectra/oauth/api"):
    return f"""name = "Get"
url = "{http}{path}"

[auth]
type = "oauth2"
grant = "{grant}"
token_url = "{http}/vectra/oauth/token"
client_id = "vectra app"
client_secret = "{secret}"
scope = "{scope}"
"""


def given(scope):
    return int(urllib.request.urlopen(f"{http}/vectra/oauth/given?scope={scope}").read())


def agent(flags, *calls):
    hello = {"protocolVersion": "2025-11-25", "capabilities": {}, "clientInfo": {"name": "test", "version": "1"}}
    messages = [{"jsonrpc": "2.0", "id": 0, "method": "initialize", "params": hello}, {"jsonrpc": "2.0", "method": "notifications/initialized"}]
    messages += [{"jsonrpc": "2.0", "id": i + 1, "method": "tools/call", "params": {"name": n, "arguments": a}} for i, (n, a) in enumerate(calls)]
    code, out, err = run("mcp", *flags, stdin="".join(json.dumps(m) + "\n" for m in messages))
    assert code == 0, code
    return out + err, {r["id"]: r["result"] for r in map(json.loads, out.splitlines()) if "id" in r}


# A person in a shell gets the token by just sending.
code, out, err = run("send", "--json", "--var", f"secret={SECRET}", "-", stdin=request("cli-send"))
assert code == 0 and json.loads(out)["status"] == 200, (code, out, err)
assert given("cli-send") == 1
code, out, err = run("send", "-", stdin=request("cli-wrong", secret="nope"))
assert code == 1 and "invalid_client" in out + err and "nope" not in out + err, (code, out, err)
code, out, err = run("send", "-", stdin=request("cli-browser", grant="authorization-code", secret=SECRET))
assert code == 1 and "browser" in out + err, (code, out, err)
code, out, err = run("to-curl", "-", "--var", f"secret={SECRET}", stdin=request("cli-curl"))
assert "YOUR_ACCESS_TOKEN" in out and SECRET not in out + err, (out, err)

with tempfile.TemporaryDirectory() as folder:
    shop = Path(folder, "collections", "Shop")
    shop.mkdir(parents=True)
    Path(shop, "collection.toml").write_text('name = "Shop"\norder = ["One.toml", "Two.toml"]\n')
    for name in ["One", "Two"]:
        Path(shop, f"{name}.toml").write_text(request("cli-run").replace('"Get"', f'"{name}"'))
    code, out, err = run("send-saved", folder, "Shop/One", "--var", f"secret={SECRET}", "--json")
    assert code == 0 and json.loads(out)["status"] == 200, (code, out, err)
    before = given("cli-run")
    code, out, err = run("run", folder, "Shop", "--var", f"secret={SECRET}")
    assert code == 0 and given("cli-run") == before + 1, (code, out, err, before, given("cli-run"))

    # Without a host that may get the client secret, an agent gets no token.
    everything, got = agent(["--allow-send", "--workspace", folder], ("send-saved", {"path": "Shop/One", "variables": {"secret": SECRET}}))
    assert got[1]["isError"] and given("cli-run") == before + 1, got[1]

    # An agent uses the login of the user's request. The API repeats the token, and the agent only sees its name.
    for name in ["One", "Two"]:
        Path(shop, f"{name}.toml").write_text(request("cli-agent", secret=SECRET).replace('"Get"', f'"{name}"'))
    everything, got = agent(["--allow-send", "--allow-secret-host", http.split("//")[1], "--workspace", folder], ("send-saved", {"path": "Shop/One"}), ("run", {"path": "Shop"}), ("send", {"request": request("cli-agent", secret=SECRET)}),
                            ("send-saved", {"path": "Shop/One", "variables": {"secret": "x"}}))
    assert not got[1].get("isError") and "Bearer {{token}}" in json.dumps(got[1]), got[1]
    assert not got[2].get("isError"), got[2]
    assert got[3]["isError"] and "saved request" in json.dumps(got[3]), got[3]
    assert given("cli-agent") == 1 and SECRET not in everything, everything
    host = http.split("//")[1]
    _, got = agent(["--allow-send", "--allow-host", "api.test", "--workspace", folder], ("send-saved", {"path": "Shop/One"}))
    assert got[1]["isError"], got[1]
print("oauth: ok")
