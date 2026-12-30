#!/usr/bin/env python3
"""Imports Postman files with the real vectra-cli, and runs what it imported. scripts/test-network.sh runs this."""
import json, os, subprocess, sys, tempfile, tomllib
from pathlib import Path

cli, http = sys.argv[1], json.loads(os.environ["VECTRA_TESTSERVER"])["http"]
SCHEMA = "https://schema.getpostman.com/json/collection/v2.1.0/collection.json"


def run(*args):
    done = subprocess.run([cli, *map(str, args)], capture_output=True, text=True, timeout=30)
    return done.returncode, done.stdout, done.stderr


def files_in(folder):
    return {p.relative_to(folder): p.read_bytes() for p in folder.rglob("*") if p.is_file()}


with tempfile.TemporaryDirectory() as top:
    top = Path(top)
    os.environ["HOME"] = os.environ["XDG_CONFIG_HOME"] = os.environ["XDG_DATA_HOME"] = str(top / "home")
    work = top / "work"
    work.mkdir()
    test = {"listen": "test", "script": {"exec": ["pm.test('has the token', () => pm.expect(pm.response.json().headers['X-Token'][0]).to.have.length(5))"]}}
    # The cookie is left out, and its value in the body too.
    example = {"name": "An example", "code": 201, "header": [{"key": "Set-Cookie", "value": "sid=s3ssion-1; Path=/"}, {"key": "X-Kind", "value": "saved"}],
               "body": '{"again": "s3ssion-1", "id": 7}', "originalRequest": {"method": "GET", "url": {"raw": "{{base}}/headers?page=2"}}}
    get = {"name": "Get", "event": [test], "response": [example],
           "request": {"method": "GET", "url": {"raw": "{{base}}/headers"}, "header": [{"key": "X-Token", "value": "{{token}}"}]}}
    (top / "shop.json").write_text(json.dumps({"info": {"name": "Shop \x1b[31m", "schema": SCHEMA}, "item": [{"name": "Users", "item": [get]}]}))
    (top / "env.json").write_text(json.dumps({"name": "Local", "_postman_variable_scope": "environment", "values": [
        {"key": "base", "value": http, "enabled": True}, {"key": "token", "value": "t0ken", "type": "secret", "enabled": True},
        {"key": "password", "value": "typed-0ne", "enabled": True}]}))
    (top / "old.json").write_text(json.dumps({"info": {"name": "Old", "schema": SCHEMA.replace("v2.1.0", "v2.0.0")}, "item": []}))
    (top / "bad.json").write_text("{ nope")

    # The bad files don't stop the good ones.
    code, out, err = run("import", work, *[top / f"{n}.json" for n in ("bad", "shop", "old", "missing", "env")])
    assert code == 1 and "Imported the collection Shop" in out and "Imported the environment Local" in out, (out, err)
    assert "isn't valid JSON" in err and "v2.1" in err and "missing.json: it can't be read" in err and "to look at: Users / Get" in err, err
    assert "the variable password looks like a secret, and was kept" in err and "typed-0ne" not in out + err, err
    assert not [p for p, text in files_in(work).items() if b"s3ssion-1" in text] and "s3ssion-1" not in out + err
    kept = tomllib.loads(next(p for p in work.rglob("Get.toml")).read_text())["examples"]
    assert [(e["name"], e["status"], e["body"]) for e in kept] == [("An example", 201, '{"again": "{{sid}}", "id": 7}')], kept
    assert "\x1b" not in out + err and "t0ken" not in out + err
    # A secret value is only in the private file, which Git ignores and other users can't read.
    held = [p.as_posix() for p, text in files_in(work).items() if b"t0ken" in text]
    assert held == [".vectra/secrets.toml"] and (work / ".vectra/.gitignore").read_text() == "*\n", held
    # Windows has other permissions, which this doesn't show.
    assert os.name == "nt" or (work / held[0]).stat().st_mode & 0o77 == 0

    # A second import changes nothing.
    before = files_in(work)
    code, out, err = run("import", work, top / "shop.json", top / "env.json", "--json")
    assert code == 1 and all("already has" in f["error"] for f in json.loads(out)["files"]) and files_in(work) == before, out

    path = "Shop \x1b[31m/Users"
    code, out, err = run("run", work, path, "--env", "Local", "--json")
    assert code == 0 and json.loads(out)["without_scripts"] == 1 and json.loads(out)["tests"] == 0, (out, err)
    code, out, err = run("run", work, path, "--env", "Local", "--allow-scripts", "--json")
    assert code == 0 and json.loads(out)["tests"] == 1 and json.loads(out)["failed_tests"] == 0, (out, err)

    # Globals join those that are there, and count last.
    (top / "globals.json").write_text(json.dumps({"name": "My Globals", "_postman_variable_scope": "globals", "values": [
        {"key": "base", "value": http}, {"key": "token", "value": "gl0bal", "type": "secret"}]}))
    code, out, err = run("import", work, top / "globals.json", "--json")
    assert code == 0 and json.loads(out)["files"][0]["kind"] == "globals" and "gl0bal" not in (work / "globals.toml").read_text(), (out, err)
    assert "globals: base, token (secret)" in run("list", work)[1]
    code, out, err = run("send-saved", work, path + "/Get", "--json")
    assert code == 0 and "gl0bal" in out, (out, err)
    code, out, err = run("send-saved", work, path + "/Get", "--env", "Local", "--json")
    assert code == 0 and "t0ken" in out and "gl0bal" not in out, (out, err)
    assert run("run", work, path)[0] == 0

    # A file that can't be saved says why, in words.
    full = top / "full"
    full.mkdir()
    (full / "collections").write_text("in the way")
    code, out, err = run("import", full, top / "shop.json")
    assert code == 1 and "can't be saved: " in err and "{" not in err and "Refused" not in err, err
    broken = top / "broken"
    (broken / "environments").mkdir(parents=True)
    (broken / "environments/Local.toml").write_text("name = ")
    code, out, err = run("list", broken)
    assert "{" not in out + err and "InvalidToml" not in out + err, (out, err)

    assert run("import", work)[0] != 0
    assert run("import", top / "nowhere", top / "env.json")[0] == 1

    # An OpenAPI description, whose requests can be sent at once.
    (top / "api.yaml").write_text(f"""openapi: 3.0.3
info: {{title: Bin}}
servers: [{{url: {http}}}]
paths:
  /status/{{code}}:
    get: {{operationId: status, parameters: [{{name: code, in: path, required: true, schema: {{type: integer, example: 204}}}}]}}
  /anything:
    post:
      operationId: echo
      requestBody: {{content: {{application/json: {{schema: {{type: object, properties: {{word: {{type: string, example: hello}}}}}}}}}}}}
""")
    (top / "old.yaml").write_text("swagger: '2.0'")
    code, out, err = run("import", work, top / "api.yaml", top / "old.yaml")
    assert code == 1 and "Imported the collection Bin" in out and "Swagger 2.0" in err, (out, err)
    assert json.loads(run("send-saved", work, "Bin/status", "--json")[1])["status"] == 204
    assert json.loads(json.loads(run("send-saved", work, "Bin/echo", "--json")[1])["text"])["json"] == {"word": "hello"}
    # And back out again, without the secret value.
    out_file = top / "out.json"
    code, out, err = run("export", work, "Shop \x1b[31m", "--output", out_file)
    assert code == 0 and out == "", (code, out, err)
    assert run("export", work, "Shop \x1b[31m", "--output", out_file)[0] == 1, "a file must not be replaced"
    back = json.loads(out_file.read_text())["item"][0]["item"][0]["response"]
    assert [(e["name"], e["code"], e["body"]) for e in back] == [("An example", 201, '{"again": "{{sid}}", "id": 7}')], back
    assert back[0]["originalRequest"]["url"]["raw"] == "{{base}}/headers?page=2", back
    again = top / "again"
    again.mkdir()
    assert run("import", again, out_file)[0] == 0
    code, out, err = run("list", again)
    assert code == 0 and "Get" in out, (code, out, err)
    code, out, err = run("export", work, "Globals", "--environment")
    assert code == 0 and json.loads(out)["_postman_variable_scope"] == "globals", (code, out, err)
    assert run("export", work, "Nothing")[0] == 1
print("ok: files from Postman and OpenAPI are imported and run")
