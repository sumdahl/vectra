#!/usr/bin/env python3
"""Runs vectra-cli with AWS signatures, JWT and OAuth 1.0 against the test server, which checks them. scripts/test-network.sh runs this."""
import json, os, subprocess, sys, tempfile
from pathlib import Path

cli, http = sys.argv[1], json.loads(os.environ["VECTRA_TESTSERVER"])["http"]
LOGINS = {
    "aws": ("aws/s3cret+key", 'type = "aws"\naccess_key = "AKIDVECTRA"\nsecret_key = "SECRET"\nregion = "eu-central-1"\nservice = "s3"\n'),
    "jwt": ("jwt s3cret ü", 'type = "jwt"\nalgorithm = "HS512"\nsecret = "SECRET"\npayload = "{}"\n'),
    "oauth1": ("c&s%ret", 'type = "oauth1"\nsignature_method = "HMAC-SHA256"\nconsumer_key = "vectra app"\nconsumer_secret = "SECRET"\n'),
}


def run(*args, stdin=""):
    done = subprocess.run([cli, *args], input=stdin, capture_output=True, text=True, timeout=30)
    return done.returncode, done.stdout, done.stderr


for kind, (secret, login) in LOGINS.items():
    named = f'name = "Get"\nmethod = "POST"\nurl = "{http}/vectra/signed/{kind}?b=2&a=1"\n\n[auth]\n' + login.replace("SECRET", "{{secret}}")
    code, out, err = run("send", "--json", "--var", f"secret={secret}", "-", stdin=named)
    assert code == 0 and json.loads(out)["status"] == 200, (kind, code, out, err)
    code, out, err = run("send", "--json", "--var", "secret=wrong", "-", stdin=named)
    assert json.loads(out)["status"] == 401, (kind, code, out, err)
    code, out, err = run("to-curl", "-", "--var", f"secret={secret}", stdin=named)
    assert code == 0 and "sign" in out + err and secret not in out + err, (kind, out, err)

    # An agent uses the saved login. The server repeats the header, and the agent sees neither the key nor the signature.
    with tempfile.TemporaryDirectory() as folder:
        shop = Path(folder, "collections", "Shop")
        shop.mkdir(parents=True)
        Path(shop, "collection.toml").write_text('name = "Shop"\norder = ["Get.toml"]\n')
        Path(shop, "Get.toml").write_text(named.replace("{{secret}}", secret), encoding="utf-8")
        hello = {"protocolVersion": "2025-11-25", "capabilities": {}, "clientInfo": {"name": "test", "version": "1"}}
        call = {"name": "send-saved", "arguments": {"path": "Shop/Get"}}
        messages = [{"jsonrpc": "2.0", "id": 0, "method": "initialize", "params": hello}, {"jsonrpc": "2.0", "method": "notifications/initialized"},
                    {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": call}]
        lines = "".join(json.dumps(m) + "\n" for m in messages)
        for flags, works in [([], False), (["--allow-secret-host", http.split("//")[1]], True)]:
            code, out, err = run("mcp", "--allow-send", *flags, "--workspace", folder, stdin=lines)
            got = {r["id"]: r["result"] for r in map(json.loads, out.splitlines()) if "id" in r}
            assert code == 0 and bool(got[1].get("isError")) != works, (kind, works, got)
            assert secret not in out + err and ("{{token}}" in out) == works, (kind, out, err)
print("signing: ok")
