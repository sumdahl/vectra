#!/usr/bin/env python3
"""Exports collections as documentation with the real vectra-cli, and reads the pages with a real HTML parser. scripts/test-network.sh runs this."""
import base64, hashlib, json, os, re, subprocess, sys, tempfile, time
from html.parser import HTMLParser
from pathlib import Path

cli = sys.argv[1]
SCHEMA = "https://schema.getpostman.com/json/collection/v2.1.0/collection.json"
VOID = {"meta", "br"}
HOSTILE = ["<script>alert(1)</script>", "<img src=x onerror=alert(1)>", "\"><svg onload=alert(1)>", "' onclick='x", "</code></pre><b>x", "</title><script>x</script>",
           "</style><script>x</script>", "<!--", "-->", "<![CDATA[", "<?x", "&lt;b&gt;", "&#60;script&#62;", "<a href=\"javascript:alert(1)\">x</a>", "[x](javascript:alert(1))",
           "javascript:alert(1)", "<base href=//evil.test>", "<meta http-equiv=refresh content=0>", "\x00<\x00script>", "\u202e<b>", "<" * 50, "`" * 7 + "\n<script>x</script>"]


class Page(HTMLParser):
    """Collects the tags, the texts, and everything that is open and never closed."""

    def __init__(self, text):
        super().__init__(convert_charrefs=True)
        self.tags, self.open, self.texts, self.ids, self.links, self.other = [], [], [], [], [], []
        self.policy = self.style = None
        self.feed(text)
        self.close()
        assert self.open == [], self.open

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, tuple(name for name, _ in attrs)))
        for name, value in attrs:
            assert not name.startswith("on") and name not in ("src", "style", "srcset", "action", "background"), (tag, name)
            if name == "id":
                self.ids.append(value)
            if name == "href":
                self.links.append(value)
        if dict(attrs).get("http-equiv") == "Content-Security-Policy":
            assert "style" not in self.tags, "the policy has to come before what it is about"
            self.policy = dict(attrs)["content"]
        if tag not in VOID:
            self.open.append(tag)

    def handle_endtag(self, tag):
        assert self.open and self.open.pop() == tag, tag

    def handle_data(self, data):
        if self.open and self.open[-1] == "style":
            self.style = (self.style or "") + data
        else:
            self.texts.append(data)

    def handle_comment(self, data):
        self.other.append(data)

    unknown_decl = handle_pi = handle_comment


def run(*args, timeout=60):
    done = subprocess.run([cli, *map(str, args)], capture_output=True, text=True, encoding="utf-8", timeout=timeout)
    return done.returncode, done.stdout, done.stderr


def collection(name, text, requests=1):
    row = {"key": text, "value": text, "description": text}
    request = {"name": text, "request": {"method": "POST", "description": text, "header": [row], "url": {"raw": "https://a.test/" + text, "protocol": "https", "host": ["a", "test"], "path": [text], "query": [row]},
                                         "body": {"mode": "raw", "raw": text}, "auth": {"type": "apikey", "apikey": [{"key": "key", "value": text}, {"key": "value", "value": "typed-s3cret"}]}}}
    # An answer comes from a server, which can be as hostile. What was sent differs, so it is shown too.
    request["response"] = [{"name": text, "code": 201, "header": [{"key": text, "value": text}, {"key": "Set-Cookie", "value": "sid=typed-s3cret"}], "body": json.dumps({"access_token": "typed-s3cret", "text": text}),
                            "originalRequest": {"method": text, "url": "https://a.test/sent", "header": [row], "body": {"mode": "raw", "raw": text}}}]
    query = {"name": text, "request": {"method": "POST", "url": {"raw": "https://a.test"}, "body": {"mode": "graphql", "graphql": {"query": text, "variables": "x" + text}}}}
    form = {"name": text, "request": {"method": "POST", "url": {"raw": "https://a.test"}, "body": {"mode": "formdata", "formdata": [{**row, "type": "text", "contentType": text}]}}}
    folder = {"name": text, "description": text, "item": [query, form]}
    return {"info": {"name": name, "description": text, "schema": SCHEMA}, "item": [request] * requests + [folder],
            "variable": [{"key": "token", "value": "hunter2-s3cret", "type": "secret"}]}


def check_page(text):
    page = Page(text)
    assert not page.other and not {"script", "img", "iframe", "link", "object", "embed", "form", "base", "svg"} & {t for t, _ in page.tags}, page.other
    assert len(set(page.ids)) == len(page.ids) and all(link[0] == "#" and link[1:] in page.ids for link in page.links), page.links
    # The policy allows nothing but this one style.
    parts = dict(p.strip().split(" ", 1) for p in page.policy.split(";"))
    digest = base64.b64encode(hashlib.sha256(page.style.encode()).digest()).decode()
    assert parts == {"default-src": "'none'", "style-src": f"'sha256-{digest}'", "base-uri": "'none'", "form-action": "'none'"}, parts
    assert "url(" not in page.style and "@import" not in page.style and "http" not in page.style
    # What a screen reader needs.
    names = [t for t, _ in page.tags]
    assert text.startswith('<!DOCTYPE html>\n<html lang="en">') and names.count("title") == names.count("h1") == names.count("main") == names.count("nav") == 1
    assert names.count("caption") == names.count("table") and all("scope" in attrs for t, attrs in page.tags if t == "th")
    for label in re.findall(r'aria-labelledby="([^"]*)"', text):
        assert label in page.ids, label
    levels = [int(t[1]) for t in names if re.fullmatch("h[1-6]", t)]
    assert all(b <= a + 1 for a, b in zip(levels, levels[1:])), levels
    return page


with tempfile.TemporaryDirectory() as top:
    top = Path(top)
    os.environ["HOME"] = os.environ["XDG_CONFIG_HOME"] = os.environ["XDG_DATA_HOME"] = str(top / "home")
    work = top / "work"
    work.mkdir()
    texts = ["x", *HOSTILE]
    for i, text in enumerate(texts):
        (top / f"{i}.json").write_text(json.dumps(collection(f"C{i}", text)))
    code, out, err = run("import", work, *[top / f"{i}.json" for i in range(len(texts))])
    assert code == 0, (out, err)

    plain = None
    for i, text in enumerate(texts):
        code, out, err = run("export", work, f"C{i}", "--docs", "html")
        assert code == 0 and "s3cret" not in out + err, (text, err)
        page = check_page(out)
        # A text of a collection adds no tag and no attribute.
        plain = plain or page.tags
        assert page.tags == plain, text
        shown = re.sub("[\x00\u202e]", "\ufffd", text)
        assert sum(shown in t for t in page.texts) >= 20, (text, page.texts)
        assert "201 Created" in out and "a.test/sent" in out, text
        code, out, err = run("export", work, f"C{i}", "--docs", "markdown")
        assert code == 0 and out.startswith(f"# C{i}\n") and "s3cret" not in out + err, (text, err)

    # A file is new, or there is none.
    page = top / "docs.html"
    code, out, err = run("export", work, "C1", "--docs", "html", "--output", page)
    assert code == 0 and out == "", (out, err)
    before = page.read_bytes()
    assert run("export", work, "C2", "--docs", "html", "--output", page)[0] == 1 and page.read_bytes() == before, "a file must not be replaced"
    for wrong in (["C1", "--docs", "pdf"], ["Globals", "--environment", "--docs", "html"], ["Nothing", "--docs", "html"]):
        code, out, err = run("export", work, *wrong)
        assert code == 1 and out == "" and err, (wrong, out)

    # Reading the workspace is in this time too.
    (top / "large.json").write_text(json.dumps(collection("Large", "Some text", 5000)))
    large = top / "large"
    large.mkdir()
    start = time.monotonic()
    assert run("import", large, top / "large.json")[0] == 0
    print(f"5,000 requests: {time.monotonic() - start:.1f} s to import them")
    start = time.monotonic()
    code, out, err = run("export", large, "Large", "--docs", "html")
    took = time.monotonic() - start
    print(f"5,000 requests: {took * 1000:.0f} ms with reading them, {len(out) // 1024} KB")
    assert took < 1
    assert code == 0 and out.count("<section") == 5003, err
    check_page(out)
print("documentation: ok")
