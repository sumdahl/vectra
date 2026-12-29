#!/usr/bin/env python3
"""Runs vectra-cli against servers that need a client certificate, which the test server makes. scripts/test-network.sh runs this."""
import base64, json, os, subprocess, sys, tempfile
from pathlib import Path

cli, at = sys.argv[1], json.loads(os.environ["VECTRA_TESTSERVER"])
mutual, asks, client = at["mutual"], at["asks"], at["client"]
host = mutual.split("//")[1]


def run(*args, stdin="", cwd=None):
    # Without a terminal, a question for a password would fail or wait.
    done = subprocess.run([cli, *args], input=stdin, capture_output=True, text=True, timeout=30, cwd=cwd, start_new_session=True)
    return done.returncode, done.stdout, done.stderr


def agent(folder, *flags):
    hello = {"protocolVersion": "2025-11-25", "capabilities": {}, "clientInfo": {"name": "test", "version": "1"}}
    messages = [{"jsonrpc": "2.0", "id": 0, "method": "initialize", "params": hello}, {"jsonrpc": "2.0", "method": "notifications/initialized"},
                {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "send-saved", "arguments": {"path": "Shop/Who"}}}]
    code, out, err = run("mcp", "--allow-send", *flags, "--workspace", folder, stdin="".join(json.dumps(m) + "\n" for m in messages))
    assert code == 0, err
    return {r["id"]: r["result"] for r in map(json.loads, out.splitlines()) if "id" in r}[1], out + err


with tempfile.TemporaryDirectory() as folder:
    Path(folder, "me.pem").write_text(client["certificate"])
    Path(folder, "me.key").write_text(client["locked_key"])
    Path(folder, "me.p12").write_bytes(base64.b64decode(client["p12"]))
    shop = Path(folder, "collections", "Shop")
    shop.mkdir(parents=True)

    def save(to, files='certificate = "me.pem", key = "me.key"', password="{{phrase}}"):
        Path(shop, "collection.toml").write_text(f'name = "Shop"\norder = ["Who.toml"]\ncertificates = [\n  {{ host = "{to}", {files}, password = "{password}" }},\n]\n')

    # The test server's own certificate is from an authority that this computer doesn't know.
    Path(shop, "Who.toml").write_text(f'name = "Who"\nurl = "{mutual}/vectra/client"\n\n[settings]\nverify_tls = false\n')
    allow = ["--allow-certificate", f"{host}={folder}/me.pem", "--allow-certificate", f"{host}={folder}/me.key"]
    phrase = ["--var", f"phrase={client['password']}"]
    save(host)
    for command, path in [("send-saved", "Shop/Who"), ("run", "Shop")]:
        code, out, err = run(command, folder, path, "--json", *phrase)
        assert code != 0 and "--allow-certificate" in out + err and "me.key" in out + err, (command, code, out, err)
        # A file that may be sent may not log in.
        code, out, err = run(command, folder, path, *phrase, "--allow-file", f"{folder}/me.pem", "--allow-file", f"{folder}/me.key")
        assert code != 0, (command, out, err)
        code, out, err = run(command, folder, path, *phrase, *allow)
        assert code == 0, (command, code, out, err)
        code, out, err = run(command, folder, path, *phrase, "--allow-certificate", f"evil.test={folder}/me.pem", "--allow-certificate", f"evil.test={folder}/me.key")
        assert code != 0, (command, out, err)
    code, out, err = run("send-saved", folder, "Shop/Who", *phrase, *allow)
    assert "vectra client" in out, (out, err)
    code, out, err = run("send-saved", folder, "Shop/Who", "--var", "phrase=wr0ng", *allow)
    assert code != 0 and "password" in out + err and "wr0ng" not in out + err, (code, out, err)
    assert run("send-saved", folder, "Shop/Who", "--allow-certificate", f"{folder}/me.pem")[0] != 0

    # An agent has it only after the user started the server with it, and sees neither the password nor the key.
    save(host, password=client["password"])
    for flags, works in [([], False), (allow, True)]:
        got, text = agent(folder, *flags)
        assert bool(got.get("isError")) != works and ("vectra client" in text) == works, (flags, got)
        assert client["password"] not in text and "PRIVATE KEY" not in text, text
    # A workspace that now names another host gets nothing.
    other = asks.split("//")[1]
    save(other, password=client["password"])
    Path(shop, "Who.toml").write_text(f'name = "Who"\nurl = "{asks}/vectra/client"\n\n[settings]\nverify_tls = false\n')
    got, text = agent(folder, *allow)
    assert got.get("isError") and "--allow-certificate" in text, got

    save(other, 'certificate = "me.p12"')
    code, out, err = run("send-saved", folder, "Shop/Who", *phrase, "--allow-certificate", f"{other}=me.p12", cwd=folder)
    assert code == 0 and "vectra client" in out, (code, out, err)
print("client certificates: ok")
