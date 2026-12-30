"""Uses `vectra-cli mock` as its users do: with curl, with Vectra itself, and with clients that are slow, hostile or a browser's."""
import json, os, socket, subprocess, sys, tempfile, time

cli = sys.argv[1]
KEY = "s3cret-" + "value-1"


def example(name, method, url, status=200, body="", kind="application/json", sent=None, extra=()):
    path = url.split("?")[0].replace("{{host}}", "").strip("/").split("/")
    query = [dict(zip(("key", "value"), p.split("="))) for p in url.split("?")[1].split("&")] if "?" in url else []
    request = {"method": method, "url": {"raw": url, "host": ["{{host}}"], "path": path, "query": query}, "header": []}
    if sent is not None:
        request["body"] = {"mode": "raw", "raw": sent, "options": {"raw": {"language": "json"}}}
    return {"name": name, "originalRequest": request, "code": status, "status": "", "header": [{"key": "Content-Type", "value": kind}, *extra], "body": body}


def item(name, *examples):
    return {"name": name, "request": examples[0]["originalRequest"], "response": list(examples)}


collection = {
    "info": {"name": "Shop", "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json"},
    "variable": [{"key": "host", "value": "https://api.test"}, {"key": "currency", "value": "NPR"}],
    "item": [
        item("List", example("all", "GET", "{{host}}/users", body='{"users":[1,2]}'), example("page 2", "GET", "{{host}}/users?page=2", body='{"users":[3]}'),
             example("broken", "GET", "{{host}}/users", 503, '{"error":"down"}')),
        item("Get", example("one", "GET", "{{host}}/users/{{id}}", body='{"id":"{{id}}","currency":"{{currency}}","key":"{{api_key}}"}')),
        item("Add", example("added", "POST", "{{host}}/users", 201, '{"id":9}', sent='{"name":"Ann","age":3}', extra=({"key": "Set-Cookie", "value": "sid=1"},)),
             example("wrong", "POST", "{{host}}/users", 422, '{"error":"name"}', sent='{"name":""}')),
        item("New", example("new", "GET", "{{host}}/new/{{id}}", body='{"id":"{{$guid}}","asked":"{{id}}"}')),
        item("Page", example("page", "GET", "{{host}}/page/{{who}}", body="<h1>{{who}}</h1>", kind="text/html")),
        item("Large", example("large", "GET", "{{host}}/large", body="x" * 200_000, kind="text/plain")),
    ],
}


class Mock:
    def __init__(self, workspace, *options):
        self.p = subprocess.Popen([cli, "mock", workspace, "Shop", "--json", "--env", "Local", *options], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        first = json.loads(self.p.stdout.readline())
        self.url, self.examples, self.port = first["url"], first["examples"], int(first["url"].rsplit(":", 1)[1])

    def line(self):
        return json.loads(self.p.stdout.readline())

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.p.terminate()
        self.p.wait(5)
        self.p.stdout.close()
        self.p.stderr.close()


def curl(*args):
    """Status, headers and body."""
    out = subprocess.run(["curl", "-sS", "--max-time", "10", "--noproxy", "*", "-i", *args], capture_output=True, check=True).stdout.decode()
    head, body = out.split("\r\n\r\n", 1)
    return int(head.split()[1]), head.lower(), body


def raw(port, data, wait=20):
    """What the server says until it closes, and how long that took."""
    with socket.create_connection(("127.0.0.1", port), 5) as s:
        s.settimeout(wait)
        started, out = time.monotonic(), b""
        s.sendall(data)
        try:
            while part := s.recv(65536):
                out += part
        except ConnectionResetError:
            pass
        return out.decode(errors="replace"), time.monotonic() - started


with tempfile.TemporaryDirectory() as home:
    work, source = os.path.join(home, "work"), os.path.join(home, "shop.json")
    environment = os.path.join(home, "env.json")
    os.mkdir(work)
    os.environ["HOME"] = os.environ["XDG_CONFIG_HOME"] = os.environ["XDG_DATA_HOME"] = os.path.join(home, "home")
    json.dump(collection, open(source, "w"))
    json.dump({"name": "Local", "values": [{"key": "api_key", "value": KEY, "type": "secret", "enabled": True}]}, open(environment, "w"))
    subprocess.run([cli, "import", work, source, environment], check=True, capture_output=True)

    with Mock(work) as m:
        assert m.examples == 9, m.examples
        assert curl(m.url + "/users")[::2] == (200, '{"users":[1,2]}')
        assert m.line() == {"method": "GET", "target": "/users", "status": 200, "example": "Shop/List/all"}
        assert curl(m.url + "/users?page=2")[2] == '{"users":[3]}'
        assert curl(m.url + "/users/")[0] == 200 and curl(m.url + "/USERS")[0] == 200
        assert curl(m.url + "/users/42")[2] == '{"id":"42","currency":"NPR","key":"{{api_key}}"}'
        status, head, body = curl("-X", "POST", "-H", "Content-Type: application/json", "-d", '{ "age": 3, "name": "Ann" }', m.url + "/users")
        # The import leaves the values of cookies out.
        assert (status, body) == (201, '{"id":9}') and "sid=1" not in head, (status, head, body)
        assert curl("-H", "Content-Type: application/json", "-d", '{"name":""}', m.url + "/users")[0] == 422
        assert curl("-H", "x-mock-response-code: 503", m.url + "/users")[0] == 503
        assert curl("-H", "x-mock-response-name: broken", m.url + "/anything")[0] == 503
        assert curl("-H", "x-mock-match-request-body: true", "-H", "Content-Type: application/json", "-d", "{}", m.url + "/users")[0] == 404
        status, _, body = curl("-X", "DELETE", m.url + "/users")
        assert status == 404 and "Shop/List/all: it answers GET" in json.loads(body)["closest"], body
        assert len(curl(m.url + "/large")[2]) == 200_000
        assert raw(m.port, b"HEAD /users HTTP/1.1\r\nHost: localhost\r\nConnection: close\r\n\r\n")[0].startswith("HTTP/1.1 404")
        # One connection for several requests.
        many = subprocess.run(["curl", "-sS", "--noproxy", "*", "-w", "%{num_connects}", m.url + "/users/1", m.url + "/users/2"], capture_output=True, text=True, check=True).stdout
        assert many.count('"id"') == 2 and many.endswith("0"), many

        # Vectra itself.
        # Each answer has other values, and a request can't ask for one.
        made = [json.loads(curl(m.url + "/new/%7B%7B$guid%7D%7D")[2]) for _ in range(2)]
        assert all(len(a["id"]) == 36 and a["asked"] == "{{$guid}}" for a in made) and made[0]["id"] != made[1]["id"], made
        sent = json.loads(subprocess.run([cli, "send", m.url + "/users/7", "--json"], capture_output=True, text=True, check=True).stdout)
        assert sent["status"] == 200 and json.loads(sent["text"])["id"] == "7", sent

        # A page on the internet whose name points to this computer, and pages of other sites.
        assert curl("-H", "Host: evil.test", m.url + "/users")[0] == 421
        assert curl("--resolve", f"evil.test:{m.port}:127.0.0.1", f"http://evil.test:{m.port}/users")[0] == 421
        for header in ("Origin: https://evil.test", "Origin: null", "Origin: http://localhost:3000", "Sec-Fetch-Site: cross-site"):
            status, head, body = curl("-H", header, m.url + "/users")
            assert status == 403 and "users\":[" not in body and "access-control" not in head, header
        assert curl("-X", "OPTIONS", "-H", "Origin: https://evil.test", "-H", "Access-Control-Request-Method: POST", m.url + "/users")[0] == 403
        status, head, body = curl(m.url + "/page/%3Cscript%3Ealert(1)%3C%2Fscript%3E")
        assert body == "<h1>&lt;script&gt;alert(1)&lt;/script&gt;</h1>" and "content-security-policy: sandbox" in head and "same-origin" in head, (status, head, body)
        # An address outside of this computer reaches nothing.
        others = {a[4][0] for a in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET)} - {"127.0.0.1", "127.0.1.1"}
        for address in others:
            try:
                socket.create_connection((address, m.port), 2).close()
                raise AssertionError(f"it listens on {address}")
            except OSError:
                pass

        # Too large, malformed and smuggled requests.
        host = b"Host: 127.0.0.1\r\n"
        for data, wanted in ((b"GET /users HTTP/1.1\r\n" + host + b"X: " + b"a" * 20_000 + b"\r\n\r\n", "431"), (b"GET /users HTTP/1.1\r\n" + host + b"X: a\r\n" * 200 + b"\r\n", "431"),
                             (b"POST /users HTTP/1.1\r\n" + host + b"Content-Length: 99999999\r\n\r\n", "413"), (b"nonsense\r\n\r\n", "400"), (b"GET /users HTTP/1.1\r\n\r\n", "400"),
                             (b"GET /users HTTP/1.1\r\n" + host + host + b"\r\n", "400"),
                             (b"POST /users HTTP/1.1\r\n" + host + b"Content-Length: 5\r\nTransfer-Encoding: chunked\r\n\r\n0\r\n\r\n", "400")):
            said, _ = raw(m.port, data)
            assert said.startswith("HTTP/1.1 " + wanted), (data[:60], said[:80])
        # A path outside of the examples is only a path.
        assert "no example" in raw(m.port, b"GET /../../etc/passwd HTTP/1.1\r\n" + host + b"Connection: close\r\n\r\n")[0].lower()

        # A client that sends half a request is dropped, and holds up nobody.
        slow = [socket.create_connection(("127.0.0.1", m.port)) for _ in range(40)]
        for s in slow:
            s.sendall(b"POST /users HTTP/1.1\r\n" + host + b"Content-Length: 10\r\n\r\nhalf")
        started = time.monotonic()
        assert curl(m.url + "/users")[0] == 200 and time.monotonic() - started < 1
        slow[0].settimeout(10)
        while slow[0].recv(4096):
            pass
        assert time.monotonic() - started < 8
        for s in slow:
            s.close()
        again = m.port

    # Stopped, and the same port is free. Linux closes the sockets of a program that was killed a few milliseconds after it ended.
    until = time.monotonic() + 1
    while True:
        try:
            socket.create_connection(("127.0.0.1", again), 1).close()
        except OSError:
            break
        assert time.monotonic() < until, "it still listens"
        time.sleep(0.01)
    with Mock(work, "--port", str(again), "--fill-secrets", "--allow-web-pages", "--match-body", "--delay", "200") as m:
        assert m.port == again
        taken = subprocess.run([cli, "mock", work, "Shop", "--port", str(again)], capture_output=True, text=True)
        assert taken.returncode == 1 and "Another program uses the port" in taken.stderr, taken
        started = time.monotonic()
        assert KEY in curl(m.url + "/users/1")[2] and time.monotonic() - started >= 0.2
        status, head, _ = curl("-H", "Origin: https://evil.test", m.url + "/users")
        assert status == 200 and "access-control-allow-origin: *" in head
        assert curl("-X", "OPTIONS", "-H", "Origin: https://a.test", "-H", "Access-Control-Request-Method: POST", m.url + "/users")[0] == 204
        assert curl("-H", "Host: evil.test", m.url + "/users")[0] == 421
        assert curl("-H", "Content-Type: application/json", "-d", "{}", m.url + "/users")[0] == 404

    for wrong in (["Nothing"], ["Shop", "--env", "No"], ["Shop", "--delay", "60001"], ["Shop", "--var", "x"]):
        assert subprocess.run([cli, "mock", work, *wrong], capture_output=True, timeout=10).returncode == 1, wrong

    # An agent can't start one, even when it may do everything else.
    ask = [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "t", "version": "1"}}},
           {"jsonrpc": "2.0", "method": "notifications/initialized"}, {"jsonrpc": "2.0", "id": 2, "method": "tools/list"}]
    served = subprocess.run([cli, "mcp", "--allow-send", "--allow-scripts", "--workspace", work], input="".join(json.dumps(a) + "\n" for a in ask), capture_output=True, text=True, timeout=20).stdout
    tools = [t["name"] for line in served.splitlines() for t in json.loads(line).get("result", {}).get("tools", [])]
    assert len(tools) > 3 and not any("mock" in t or "serve" in t for t in tools), tools
print("mock: ok")
