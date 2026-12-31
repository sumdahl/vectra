#!/usr/bin/env python3
"""A load test with the real vectra-cli, only against the test server of this computer. scripts/test-network.sh runs this."""
import json, os, subprocess, sys, tempfile, time
from pathlib import Path

cli, servers = sys.argv[1], json.loads(os.environ["VECTRA_TESTSERVER"])
http = servers["http"]
host = http.split("//")[1]


def load(*args, path="Shop/Fast", users=4, seconds=1):
    done = subprocess.run([cli, "load", top, path, "--users", str(users), "--seconds", str(seconds), *args], capture_output=True, text=True, timeout=25)
    return done.returncode, done.stdout, done.stderr


with tempfile.TemporaryDirectory() as top:
    shop = Path(top) / "collections/Shop"
    shop.mkdir(parents=True)
    (shop / "collection.toml").write_text('name = "Shop"\n')

    def request(name, url, after="", secret=""):
        (shop / f"{name}.toml").write_text(f'name = "{name}"\nmethod = "GET"\nurl = {json.dumps(url)}\n[scripts]\npost_response = {json.dumps(after)}\n')

    request("Fast", http + "/vectra/json?size=100")
    request("Tenth", http + "/delay/0.1")
    request("Broken", http + "/status/503")
    request("Script", http + "/delay/0.1", "pm.test('ok', () => pm.response.to.have.status(200))")
    request("Unknown", "{{nowhere}}/x")

    # Without the host's name, nothing is sent.
    code, out, err = load()
    assert code == 1 and f"--allow-host {http}" in err and not out, (code, out, err)
    assert load("--allow-host", "example.com")[0] == 1
    assert load("--allow-host", host, users=101)[0] == 1 and load("--allow-host", host, users=0)[0] == 1
    assert load("--allow-host", host, path="Shop/Unknown")[0] == 1

    code, out, err = load("--allow-host", host, "--json", "--max-p95", "90", path="Shop/Tenth", users=10, seconds=2)
    r = json.loads(out)
    # On Windows, fewer users than asked for can be there.
    assert code == 4 and not r["passed"] and r["missed"] and r["asked_users"] == 10 and r["failed"] == 0, (code, r)
    assert 100 <= r["middle_ms"] < 130 and r["requests"] >= r["users"] * 15 and not r["held_back"], r
    code, out, err = load("--allow-host", http, "--max-p95", "1000", "--max-p99", "1000", path="Shop/Tenth")
    assert code == 0 and "per second" in out and "MISSED" not in out and "0 s: " in err, (code, out, err)

    code, out, err = load("--allow-host", host, "--json", path="Shop/Broken")
    r = json.loads(out)
    assert code == 4 and r["errors"][0]["kind"] == "Status 503" and r["failed"] == r["requests"] == r["answered"] > 0, r
    assert load("--allow-host", host, "--max-errors", "100", path="Shop/Broken")[0] == 0
    for wrong in ["nan", "inf", "-1", "101"]:
        code, out, err = load("--allow-host", host, f"--max-errors={wrong}", path="Shop/Broken")
        assert code == 1 and "from 0 to 100" in err, (wrong, code, out, err)

    request("Hangs", http + "/vectra/hang?name=cli&after=200")
    code, out, err = load("--allow-host", host, "--json", "--max-p95", "300", path="Shop/Hangs", users=10, seconds=3)
    r = json.loads(out)
    assert code == 4 and r["p95_ms"] < 300 and r["silent_ms"] > 1500 and any("The server stopped answering" in m for m in r["missed"]), r

    code, out, err = load("--allow-host", host, "--allow-scripts", "--json", path="Shop/Script")
    assert code == 0 and json.loads(out)["failed"] == 0, (code, out, err)
print("ok: a load test, its limits, and the hosts that it needs")
