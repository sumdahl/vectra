# Collection documentation

Exports a collection as one web page or as Markdown, for people who don't have Vectra. Issue: #121.

## Try it

| Step | What you should see |
|---|---|
| 1. In the sidebar, open the **...** menu of a collection, press **Export**, and pick **Web page** | The dialog asks for a folder |
| 2. Type a folder and confirm | "Exported", with the path of a new `.html` file |
| 3. Do it again | A second file with a number. The first one is unchanged |
| 4. Open the page in a browser without a network | The contents, then each folder and request in the order of the sidebar |
| 5. Press an entry of the contents | The page jumps to that request |
| 6. Switch the system between light and dark | The page follows |
| 7. Print it, or look at the print preview | Dark text on white, also when the system is dark |
| 8. Go through the page with a screen reader | It reads the headings by level, the contents as a list, and each table with its name and columns |
| 9. Search the file for the value of a secret variable, and for a password that you typed under Authorization | Neither is in it. A variable is there as `{{name}}` |
| 10. Give a request the name `<script>alert(1)</script>` and export again, also as **Markdown** | The name is shown as you typed it, and nothing runs |
| 11. `vectra-cli export FOLDER "Shop" --docs html --output shop.html` | The same page. `--docs markdown` writes Markdown. It never replaces a file |

It passes when every step matches.

## What is in it

- For each request: name, method, address, path values, params, headers, body, kind of login and description. A row that is switched off says "(off)".
- GraphQL has its query and variables, gRPC its method, metadata and message, MCP its tool and arguments. A WebSocket request says so in place of a method.
- Its [examples](examples.md): name, status, headers and body. What was sent is there when it isn't what the request has now. They are cleaned once more, as for a new example.
  A body that isn't text is only there as its size.
- **Not in it:** scripts, settings, certificates and the values of variables.
- **Secret values that Vectra knows are never in it.** This is stricter than the [Postman export](postman-export.md): a login only has its kind, also when a token was typed in full.
  Values of `Authorization`, `Proxy-Authorization` and `Cookie` headers, of headers, params, path values and form fields with names such as `api_key`, and a login or a token in an address
  are left out unless they are a variable. In a JSON body, `{{name}}` takes the place of a text whose field has such a name. The dialog lists all of them.
  The value of a secret variable that was typed somewhere else becomes `{{name}}`.

## How it stays safe

Collections come from strangers, so every text in one could be an attack.

- In HTML, a text is only ever between tags, and escaped. The only links are to places in the page.
- The page has a content security policy that allows nothing but its own style, by its hash: no scripts, no pictures and no network.
- In Markdown, characters with a meaning are escaped, and a block of code ends with more backticks than its text has.
- Characters that are invisible or turn text around are replaced by `U+FFFD`. Two stay, because emoji and some languages need them: `U+200C` and `U+200D`.

## Checked

- `scripts/test_docs.py` exports hostile collections with the real program and reads the pages with Python's HTML parser. Each has the same tags as a harmless one.
  It also checks the policy, the hash, the links, the levels of headings and the names of tables.
- The Markdown of 59 hostile texts and of 400 random ones, in each field, was rendered by Blood's `md` in GitHub's dialect, with HTML allowed. It has the same tags as harmless text.
  189 were also compared once with `markdown-it` and `marked`. That isn't a permanent test.
- 5,000 requests with a small example each take about 0.4 s, with reading the workspace. The test fails at 1 s. With 60 MB of bodies and examples it takes about 2 s.
  The window makes the file on another thread.
- The page was looked at in Chromium in light, dark and as a PDF, and the dialog in both themes. The contrast of text is at least 10 to 1.
- **Not checked:** a real screen reader, a printer, GitHub's own page, the steps above by a person (a script did them in the installed program), macOS and Windows.

## Known problems

- Markdown in a description is shown as it was typed, because it could have links and pictures.
- A secret that isn't a secret variable is in the file when nothing says what it is, such as in a field called `id`, in a description, or in a body that isn't JSON. Look at the page before you share it.
- The words of the page are English.

## Where it lives

- `vectra/collection_docs.blood`: writes both formats.
- `vectra-app/library/`: the dialog. The file is made on the disk's thread. `vectra-cli/import.blood`: the command.
