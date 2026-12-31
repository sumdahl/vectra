#!/usr/bin/env python3
"""Runs the code that `vectra-cli to-code` writes, and compares what arrives with what Vectra sends. scripts/test-network.sh runs this."""
import json, os, shutil, subprocess, sys, tempfile
from pathlib import Path

cli, http = sys.argv[1], json.loads(os.environ["VECTRA_TESTSERVER"])["http"]
body = '{"a": "\\"q\\" \'s\' `b` ${x} $(y) \\\\ é😀",\n\t"b": "\u2028\u202e\ufeff"}'
requests = [
    {"method": "POST", "url": f"{http}/anything?q=a%20b&r=%22%27", "body": body, "headers": [("Content-Type", "application/json"), ("X-Quote", "\"it's\" \\ `x` ${y}"), ("X-Word", "naïve")]},
    {"method": "PUT", "url": f"{http}/anything", "body": "no type", "headers": []},
    {"method": "GET", "url": f"{http}/anything", "body": "", "headers": [("Accept", "text/plain")]},
    # Programs don't agree on a URL without a scheme, on dots, on a user in the URL, and on spaces around a value.
    {"method": "POST", "url": f"{http.removeprefix('http://')}/x/.././y/../anything?q=/../", "body": '"b"', "headers": [("X-Space", " a ")]},
    {"method": "PATCH", "url": f"{http.replace('://', '://me%40x:p@')}/anything", "body": '"b"', "headers": []},
    {"method": "PUT", "url": f"{http.replace('://', '://me:p@')}/anything", "body": '"b"', "headers": [("Authorization", "Bearer x")]},
]
have_requests = subprocess.run([sys.executable, "-c", "import requests"], capture_output=True).returncode == 0
programs = {"curl": ("run.sh", ["sh"]), "javascript": ("run.mjs", ["node"]), "python": ("run.py", [sys.executable]), "go": ("run.go", ["go", "run"])}


def request_file(r):
    rows = ", ".join(f"{{ name = {json.dumps(n)}, value = {json.dumps(v, ensure_ascii=False)} }}" for n, v in r["headers"])
    kind = "json" if r["headers"] else "text"
    text = f'method = "{r["method"]}"\nurl = {json.dumps(r["url"])}\nheaders = [{rows}]\n[settings]\nfollow_redirects = false\n'
    return text + (f'[body]\ntype = "raw"\nformat = "{kind}"\ntext = {json.dumps(r["body"], ensure_ascii=False)}\n' if r["body"] else "")


def arrived(text, names):
    seen = json.loads(text)
    headers = {k.lower(): v for k, v in seen["headers"].items()}
    return seen["method"], seen["url"], seen.get("data"), {n.lower(): headers.get(n.lower()) for n in [*names, "Content-Type", "Authorization"]}


with tempfile.TemporaryDirectory() as top:
    for r in requests:
        source, names = request_file(r), [n for n, _ in r["headers"]]
        sent = subprocess.run([cli, "send", "-"], input=source.encode(), capture_output=True, timeout=30)
        assert sent.returncode == 0, sent.stderr
        wanted = arrived(sent.stdout.decode(), names)
        assert wanted[2] == r["body"] or not r["body"], wanted
        for language, (file, command) in programs.items():
            if not shutil.which(command[0]) or (language == "python" and not have_requests):
                print(f"{language} isn't installed, so its code isn't run")
                continue
            if os.name == "nt" and language == "curl" and not source.isascii():
                print("curl on Windows can't take every character from a command line, so that code isn't run")
                continue
            made = subprocess.run([cli, "to-code", "-", "--language", language], input=source.encode(), capture_output=True, timeout=30)
            assert made.returncode == 0, made.stderr
            path = Path(top) / file
            path.write_bytes(made.stdout)
            ran = subprocess.run([*command, str(path)], capture_output=True, timeout=120, cwd=top)
            assert ran.returncode == 0, (language, made.stdout.decode(), ran.stderr.decode())
            text = ran.stdout.decode()
            got = arrived(text if language == "curl" else text.split(" ", 1)[1], names)
            assert got == wanted, (language, got, wanted, made.stdout.decode())
print("ok: the code for other programs sends the same request")
