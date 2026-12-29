# Saved examples

Keeps answers of a server with their request, so that everybody who has the collection sees what the API sends. The mock server will answer with them. Issue: #123.

## Try it

Start with an open workspace. Run `cd testserver && go run .` in another terminal. `HTTP` is the `http` address that it prints.

| Step | What you should see |
|---|---|
| 1. Save a request to `HTTP/headers`, with the header `X-Kind: one`. Send it, and press **Save as example** beside the answer | A screen with "Looking for secrets...", then the status, a name, the headers and the body. The folder of the workspace has nothing new |
| 2. Type the name "Found", and press **Save** or Ctrl+S | "Found" with its status is below the request in the sidebar, and `[[examples]]` is at the end of the request's file |
| 3. Press the small arrow on the request's row | The examples close, and open again |
| 4. Open the example and press **What was sent** | The method, URL, params, headers and body of the request |
| 5. Press **Open as request** | A new tab with that request. It isn't saved |
| 6. Open the example, change the body, and click another request | Vectra asks. Cancel keeps the change |
| 7. In "..." of the example, press Rename, Duplicate and Delete | Each does what it says, also in the file |
| 8. Make a secret variable `token` with the value `abc-12345`. Send a request to `HTTP/anything` with the body `{"a": "{{token}}", "password": "hunter2-long", "id": "other-67890"}`, and save an example of it | The answer has `{{token}}` and `{{password}}`. The list says what was replaced. **`other-67890` is still there**, because nothing says that it is a secret |
| 9. Paste `abc-12345` into the body, and press Save | It becomes `{{token}}`, and nothing is written. Save writes it |
| 10. `grep -r abc-12345` in the workspace | Only a file in `.vectra` has it |
| 11. Send a request with an answer between 64 KB and 1 MB, and one with a picture. Save an example of each | A file such as `Get - 200 OK.example.json` or `.example.png` is beside the request's file |
| 12. Import a Postman collection that has saved examples | They are below their requests |
| 13. Export it, and import the file in Postman | The same examples |
| 14. Import an OpenAPI description with example answers | They are below their requests |

It passes when every step matches. Step 8 matters most.

## What is saved

The name, the status, the headers, the body, and what was sent: method, URL, params, headers and body as they were typed, so variables stay `{{names}}`. Authorization, scripts and
settings aren't a part of it. `Content-Encoding`, `Content-Length` and `Transfer-Encoding` are left out, because the body is saved as it was read, not as it was sent over the network.

    [[examples]]
    name = "Found"
    status = 200
    headers = [
      { name = "Content-Type", value = "application/json" },
    ]
    body = "{\"id\": 7}"

    [examples.request]
    method = "GET"
    url = "{{base}}/users/7"

A body that is larger than 64 KB or isn't text has a file of its own, and `body_file` names it. A file without examples is the same as before.

## Secrets

These files go to Git, so an example is shown as it will be written before anything is written. Vectra replaces or empties:

- the values of secret variables, and other secrets of the workspace, wherever they are: `{{name}}` takes their place
- tokens that Vectra got to send the request, what the request logged in with, and what scripts set in secret variables
- the values of `Authorization`, `Proxy-Authorization`, `Cookie` and `Set-Cookie`, and of headers, params and form fields with names such as `api_key`. What they had is looked for in the body too
- the login and the part after `#` in the URL, and the same and tokens in the headers `Location`, `Content-Location` and `Referer`
- in JSON, texts whose field has such a name, and signed tokens (JWT). For what remains, the screen says "Still in it, and may be secret".
  When you add such a field and press Save, it is named first, and the next Save writes it

**It can't find:**

- a new token or key in a field whose name doesn't say so, such as `id` or `value`, in text that isn't JSON, or that is a number, such as `"otp": 123456`
- a cookie that Vectra sent from its [cookies](cookies.md) and that the server repeats
- a secret that is split, encoded in another way than Base64, JSON or a URL, or shorter than 8 characters, unless it is a secret of the workspace
- names, addresses, and anything else about people
- what is inside a picture, a PDF or an archive. A body that isn't text is only searched for known secrets as they are, and then isn't kept at all

So look at an example before you save it. Once it is in Git, deleting it there doesn't remove it from the history.

An import can't show each example, so it cleans them in the same way, but only lists fields that look like secrets instead of replacing them.

## Checked

- Automated tests: files with examples are read back the same, 500 random collections go to a Postman file and back, bodies in files of their own are written, replaced, renamed and
  removed, a crash at every step of a save, a link or a changed file in the place of a body, every way that a secret is hidden, and the whole path in the window.
- `scripts/test_import.py` imports and exports an example with the real program, and looks for its cookie in every file.
- `scripts/budgets/library.py`: 5,000 requests with two examples each, of 2 KB, on Linux. The numbers are in [Budgets](budgets.md).
- Pictures of every state in both themes, and 640 wide, on Linux.
- **Not checked:** the steps above by hand, a collection from Postman's own program, a screen reader, macOS and Windows.

## Known problems

- Bodies can have 1 MB, and a request 100 examples. All of them are in memory while the workspace is open.
- Each save copies the whole collection, examples too, before the library's thread writes it. With 5,000 requests and 20 MB of examples, that frame takes about 18 ms. More examples take longer.
- gRPC, MCP, WebSocket and event streams have no examples.
- The [documentation](collection-docs.md) of a collection doesn't show its examples, and doesn't say so.
- Changes on the screen of an example aren't kept after a crash, as unsaved tabs are.
- A name that is typed in Rename isn't searched for secrets.
- Only the first 20 texts that look like secrets are replaced. The others are named.
- A body that isn't text can't be shown or changed.
- A login header stays empty, also when it only had a `{{name}}`.
- When Git changes line ends, it changes a body in a file of its own too. `*.example.* -text` in `.gitattributes` stops that.
- When a crash leaves such a file behind, the next save of an example with that name stops and names the file. Delete it then, and save again.
- When many examples in a folder name the same file, only 16 MB of repeated bodies are read. A request that needs more isn't loaded, and Vectra says so.
- When a row of the sidebar has the focus and you scroll it away with the mouse, the focus is lost. Tab starts at the top of the window then. The arrow keys, Page Up and Page Down keep it.
- An older Vectra can't open a request that has examples.

## Where it lives

`vectra/example.blood` has the types and the format, `vectra/example_secrets.blood` finds secrets, and `vectra/store/collections_files.blood` writes the bodies.
`vectra-app/library/example_screen.blood` and `example_view.blood` have the screen, and `tree_scroll.blood` says which rows of the sidebar are drawn.
