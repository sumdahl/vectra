#!/usr/bin/env python3
"""Runs a collection with real scripts through the real vectra-cli, as a shell and as an AI agent. scripts/test-network.sh runs this."""
import json, os, subprocess, sys, tempfile, urllib.request
from pathlib import Path
from xml.etree import ElementTree

cli, http = sys.argv[1], json.loads(os.environ["VECTRA_TESTSERVER"])["http"]


def run(*args, stdin=""):
    done = subprocess.run([cli, *args], input=stdin, capture_output=True, text=True, timeout=20)
    return done.returncode, done.stdout, done.stderr


def agent(flags, path, variables):
    """The result of the tool `run`."""
    hello = {"protocolVersion": "2025-11-25", "capabilities": {}, "clientInfo": {"name": "test", "version": "1"}}
    messages = [{"jsonrpc": "2.0", "id": 0, "method": "initialize", "params": hello}, {"jsonrpc": "2.0", "method": "notifications/initialized"},
                {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "run", "arguments": {"path": path, "variables": variables}}}]
    code, out, err = run("mcp", *flags, stdin="".join(json.dumps(m) + "\n" for m in messages))
    assert code == 0, err
    return {r["id"]: r["result"] for r in map(json.loads, out.splitlines()) if "id" in r}[1]["structuredContent"]


def request(name, method, path, before="", after="", body=""):
    text = lambda s: json.dumps(s)  # A JSON string is a TOML string too.
    out = f"name = {text(name)}\nmethod = {text(method)}\nurl = {text(http + path)}\n"
    if body:
        out += f'[body]\ntype = "raw"\nformat = "json"\ntext = {text(body)}\n'
    return out + f"[scripts]\npre_request = {text(before)}\npost_response = {text(after)}\n"


# The first request reads a token from its answer, and the second one uses it.
with tempfile.TemporaryDirectory() as top:
    users = Path(top) / "collections/Shop/Users"
    users.mkdir(parents=True)
    (users.parent / "collection.toml").write_text(
        """name = "Shop"\n[scripts]\npost_response = "pm.test('is JSON', () => pm.response.to.be.json)"\n""")
    (users / "folder.toml").write_text('name = "Users"\norder = ["Login.toml", "Me.toml"]\n')
    (users / "Login.toml").write_text(request(
        "Login", "POST", "/anything/login", "pm.variables.set('nonce', 'n' + 41)",
        "pm.collectionVariables.set('token', JSON.parse(pm.response.json().data).key)", '{"key":"{{nonce}}"}'))
    (users / "Me.toml").write_text(request("Me", "GET", "/anything/me?t={{token}}", after="""
        pm.test("uses the token", () => pm.expect(pm.response.json().url).to.include("t=n41"));
        pm.test("compares", () => pm.expect(1).to.equal(Number(pm.variables.get("want"))));
        console.log("done \\u001b[31m");
    """))
    code, out, err = run("run", top, "Shop", "--allow-scripts", "--var", "want=1")
    assert code == 0 and "2 requests, 0 failed. 4 tests, 0 failed." in out and "\x1b" not in out, (code, out, err)

    junit = Path(top) / "out.xml"
    assert run("run", top, "Shop/Users", "--repeat", "0")[0] == 1
    code, out, err = run("run", top, "Shop/Users", "--allow-scripts", "--var", "want=2", "--json", "--junit", str(junit), "--repeat", "2")
    report = json.loads(out)
    assert code == 4 and report["requests"] == 4 and report["failed_tests"] == 2 and not report["passed"], (code, out, err)
    suite = ElementTree.parse(junit).getroot()
    assert suite.get("tests") == "8" and len(suite.findall(".//failure")) == 2

    # Once for each row, with the row's values in the request and in the scripts.
    (users / "Row.toml").write_text(request("Row", "GET", "/anything/{{who}}", after="""
        const at = pm.info.iteration, name = pm.iterationData.get("who");
        pm.test(`${at + 1} of ${pm.info.iterationCount}`, () => pm.expect(pm.response.json().url).to.include("/anything/" + ["sam", "kim"][at]));
        pm.test("has its row", () => pm.expect(pm.iterationData.toObject()).to.eql({ who: ["sam", "kim"][at], note: "a,b" }));
    """))
    data = Path(top) / "rows.csv"
    data.write_text('who,note\nsam,"a,b"\nkim,"a,b"\n')
    code, out, err = run("run", top, "Shop/Users/Row", "--allow-scripts", "--data", str(data))
    assert code == 0 and "2 of 2" in out and "Shop/Users/Row (2):" in out and "2 requests, 0 failed. 6 tests, 0 failed." in out, (code, out, err)
    data.write_text("who,note\nsam\n")
    code, out, err = run("run", top, "Shop/Users/Row", "--data", str(data))
    assert code == 1 and "line 2 of the data file has 1 values" in err and not out, (code, out, err)
    data.write_bytes("who\nJos\u00e9\n".encode("latin-1"))
    code, out, err = run("run", top, "Shop/Users/Row", "--data", str(data))
    assert code == 1 and "isn't UTF-8 text" in err and not out, (code, out, err)

    code, out, _ = run("run", top, "Shop/Users/Login", "--var", "nonce=x")
    assert code == 0 and "The scripts of 1 requests didn't run" in out, out
    assert run("run", top, "Shop/Nope", "--allow-scripts")[0] == 1

    assert agent(["--allow-send", "--workspace", top], "Shop/Users/Login", {"nonce": "x"})["without_scripts"] == 1
    ran = agent(["--allow-send", "--workspace", top, "--allow-scripts"], "Shop", {"want": "2"})
    assert ran["failed_tests"] == 1 and not ran["steps"][0]["passed"] and ran["steps"][0]["path"] == "Shop/Users/Me", ran

# With --cookies, a login works for the requests after it. Without it, and in the next run, nothing is kept.
with tempfile.TemporaryDirectory() as top:
    shop = Path(top) / "collections/Shop"
    shop.mkdir(parents=True)
    (shop / "collection.toml").write_text('name = "Shop"\norder = ["Login.toml", "Me.toml"]\n')
    (shop / "Login.toml").write_text(request("Login", "GET", "/cookies/set?session=abc"))
    (shop / "Me.toml").write_text(request("Me", "GET", "/cookies", after="pm.test('logged in', () => pm.expect(pm.response.text()).to.include('abc'))"))
    for flags, code in [(["--cookies"], 0), ([], 4)]:
        got, out, err = run("run", top, "Shop", "--allow-scripts", *flags)
        assert got == code, (flags, out, err)
    assert run("run", top, "Shop/Me", "--allow-scripts", "--cookies")[0] == 4

# What a script prints can be read by everybody who sees the log of CI, and the JUnit file too.
with tempfile.TemporaryDirectory() as top:
    shop = Path(top) / "collections/Shop"
    shop.mkdir(parents=True)
    (Path(top) / "environments").mkdir()
    (Path(top) / "environments/Local.toml").write_text('name = "Local"\n[[variables]]\nname = "token"\nsecret = true\n')
    (shop / "collection.toml").write_text('name = "Shop"\n')
    (shop / "Me.toml").write_text(request("Me", "GET", "/anything?t={{token}}", after="""
        console.log(pm.environment.get("token"), btoa("x" + pm.environment.get("token")));
        pm.test("has " + pm.response.json().args.t, () => pm.expect(pm.response.json().args.t).to.equal("no"));
        pm.environment.set("token", "n3w-" + "s3cret"); console.log(pm.environment.get("token"));
    """))
    junit = Path(top) / "out.xml"
    for more in ([], ["--json"]):
        code, out, err = run("run", top, "Shop", "--env", "Local", "--var", "token=fr0m-ci-s3cret", "--allow-scripts", "--junit", str(junit), *more)
        assert code == 4 and "has {{token}}" in out and "s3cret" not in out + err + junit.read_text(), (code, out, err)

# Dynamic variables get new values for each request, and the same ones when it is sent again after a redirect or a digest login.
with tempfile.TemporaryDirectory() as top:
    shop = Path(top) / "collections/Shop"
    shop.mkdir(parents=True)
    (shop / "collection.toml").write_text('name = "Shop"\n')
    (shop / "Echo.toml").write_text(request("Echo", "POST", "/anything/{{$guid}}?t={{$timestamp}}", "pm.variables.set('made', pm.variables.replaceIn('{{$guid}}'))", """
        const body = JSON.parse(pm.response.json().data), ids = [pm.response.json().url.split("/").pop().split("?")[0], body.a, body.b, body.made, pm.variables.replaceIn("{{$guid}}")];
        pm.test("five values", () => { for (const id of ids) pm.expect(id).to.match(/^[0-9a-f-]{36}$/); pm.expect(new Set(ids).size).to.equal(5); });
        pm.test("the time", () => pm.expect(Math.abs(Date.now() / 1000 - Number(pm.response.json().args.t))).to.be.below(30));
        console.log(body.a);
    """, '{"a":"{{$guid}}","b":"{{$guid}}","made":"{{made}}","name":"{{$randomFullName}}"}'))
    code, out, err = run("run", top, "Shop", "--allow-scripts", "--repeat", "3", "--json")
    logs = [log["text"] for step in json.loads(out)["steps"] for log in step["logs"]]
    assert code == 0 and len(set(logs)) == 3, (code, out, err)
    echoed = agent(["--allow-send", "--workspace", top, "--allow-scripts"], "Shop", {})
    assert echoed["failed_tests"] == 0 and echoed["requests"] == 1, echoed

    (shop / "Echo.toml").write_text(request("Echo", "POST", "/vectra/seen/dynamic?to=/vectra/seen/dynamic-moved", body='{"id":"{{$guid}}"}') + '[auth]\ntype = "digest"\nusername = "u"\npassword = "p"\n')
    run("run", top, "Shop")
    bodies = []
    for name in ["dynamic", "dynamic-moved"]:
        with urllib.request.urlopen(f"{http}/vectra/seen/{name}/all") as answer:
            came = [seen["body"] for seen in json.load(answer) if seen["body"]]
            assert came, name
            bodies += came
    assert len(bodies) > 2 and len(set(bodies)) == 1 and "{{" not in bodies[0], bodies

    (shop / "Echo.toml").write_text(request("Echo", "GET", "/anything?x={{$randomNothing}}"))
    code, out, err = run("run", top, "Shop")
    assert code == 4 and "there is no dynamic variable {{$randomNothing}}" in out, (code, out, err)

print("ok: a collection with scripts, as a shell and as an agent")
