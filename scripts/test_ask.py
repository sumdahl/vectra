#!/usr/bin/env python3
"""Runs `vectra-cli ask` against a fake AI provider that speaks both formats. scripts/test-network.sh runs this."""
import json, os, subprocess, sys, tempfile, threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

cli, http = sys.argv[1], json.loads(os.environ["VECTRA_TESTSERVER"])["http"]
script, seen = [], []  # What the provider answers next, and what it was asked.


class Provider(BaseHTTPRequestHandler):
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        seen.append((self.path, dict(self.headers), body))
        text, calls = script.pop(0) if len(script) > 1 else script[0]
        if self.path.endswith("/messages"):
            content = [{"type": "text", "text": text}] if text else []
            content += [{"type": "tool_use", "id": f"t{i}", "name": n, "input": a} for i, (n, a) in enumerate(calls)]
            answer = {"content": content, "stop_reason": "tool_use" if calls else "end_turn"}
        else:
            message = {"role": "assistant", "content": text or None}
            if calls:
                message["tool_calls"] = [{"id": f"t{i}", "type": "function", "function": {"name": n, "arguments": json.dumps(a)}} for i, (n, a) in enumerate(calls)]
            answer = {"choices": [{"message": message, "finish_reason": "tool_calls" if calls else "stop"}]}
        data = json.dumps(answer).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *_):
        pass


server = HTTPServer(("127.0.0.1", 0), Provider)
threading.Thread(target=server.serve_forever, daemon=True).start()
url = f"http://127.0.0.1:{server.server_port}/v1"


def ask(format, *flags, answers, env=None):
    script[:], seen[:] = answers, []
    clean = {k: v for k, v in os.environ.items() if not k.endswith("_API_KEY")}
    done = subprocess.run([cli, "ask", "is it up?", "--provider", format, "--model", "m", *flags], capture_output=True, text=True, timeout=30, env=clean | (env or {}))
    return done.returncode, done.stdout, done.stderr


with tempfile.TemporaryDirectory() as top:
    shop = Path(top) / "collections/Shop"
    shop.mkdir(parents=True)
    (shop / "collection.toml").write_text('name = "Shop"\n')
    (shop / "Get.toml").write_text(f'name = "Get"\nmethod = "GET"\nurl = "{http}/status/204"\n')
    work = [("I'll look.", [("list", {})]), ("", [("send-saved", {"path": "Shop/Get"}), ("nonsense", {})]), ("It is \x1b[31mup.", [])]
    for format, path in [("anthropic", "/v1/messages"), ("openai", "/v1/chat/completions")]:
        code, out, err = ask(format, "--url", url, "--key-env", "MY_KEY", "--workspace", top, "--allow-send", answers=work, env={"MY_KEY": "s3cret"})
        assert code == 0 and out == "I'll look.\nIt is  [31mup.\n", (code, out, err)
        assert '> send-saved {"path":' in err and "no tool with this name" in err and "s3cret" not in out + err, err
        assert [p for p, _, _ in seen] == [path] * 3
        assert "s3cret" in " ".join(seen[0][1].values())
        last = json.dumps(seen[2][2]["messages"])
        assert "Shop/Get" in last and "204" in last and "there is no tool" in last

        # Without --allow-send the model is told that sending is off.
        code, out, err = ask(format, "--url", url, "--workspace", top, answers=work)
        assert code == 0 and "--allow-send" in json.dumps(seen[2][2]["messages"]) and "204" not in json.dumps(seen[2][2]["messages"][3:]), err
        assert not any(k.lower() in ("x-api-key", "authorization") for k in seen[0][1])

    code, _, err = ask("openai", "--url", url, answers=[("", [("list", {})])])
    assert code == 1 and "without finishing" in err and len(seen) == 40, err

# The usual key never goes to another address, and is never asked for in an argument.
ask("openai", "--url", url, answers=[("Hi", [])], env={"OPENAI_API_KEY": "s3cret"})
assert seen and "s3cret" not in str(seen)
code, _, err = ask("anthropic", answers=[("Hi", [])])
assert code == 1 and "ANTHROPIC_API_KEY" in err and not seen, err
code, _, err = ask("openai", "--url", "http://example.com/v1", answers=[("Hi", [])])
assert code == 1 and "https://" in err and not seen
assert ask("other", answers=[("Hi", [])])[0] == 1
print("ok: an AI model with both formats of provider")
