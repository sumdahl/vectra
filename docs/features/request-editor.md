# Request editor

Edit a whole request: method, params, authorization, headers, body and settings. Issues: #22, #37, #57.

## Try it

Start the test server and Vectra as in [Sending](sending.md). `HTTP` and `EXPIRED` are the `http` and `expired` addresses it prints.

| Step | What you should see |
|---|---|
| 1. Pick POST in the method menu | The menu lies over the page and closes. The method changes colour in the tab too |
| 2. Pick Custom... and type `PURGE` | The tab shows `PURGE` |
| 3. Type `HTTP/anything?a=1&b=2` as the URL | Params shows two rows |
| 4. Untick `b`, then change `a` to `x y&z` | The URL follows: `b` is gone, and the `&` is written `%26` |
| 5. Send it as a POST | The response has `a` once, with the value `x y&z` |
| 5a. Type `HTTP/anything/:id/x` as the URL | Params shows **Path variables** with `:id`. The port in `HTTP` has no row |
| 5b. Give `:id` the value `a/b 100%`, and send | The response's URL has `/anything/a%2Fb%20100%25/x` |
| 5c. Erase `id` letter by letter, and type it again | The value is still there |
| 5d. Remove `/:id` from the URL | The row goes, and so does the title |
| 6. Authorization, Basic: `sam` and `pw`. Send `HTTP/basic-auth/sam/pw` | `200 OK`. With a wrong password, `401` |
| 7. Leave the Authorization tab and come back | The password is dots until you press Show |
| 8. Body, form-data: add a field. Send to `HTTP/anything` | The response lists the field and `multipart/form-data` |
| 9. Switch to raw, type `{"n":1.50}` on several lines, then switch to form-data and back | Nothing is lost. The JSON has colours |
| 9a. Select a word in the raw body, press Ctrl+X, then Ctrl+V | The word goes and comes back. The tab shows that it was edited |
| 9b. With the caret in the raw body, press Ctrl+Enter | The request is sent |
| 9c. Move to the Headers tab with Tab, and press Enter | The tab opens. Nothing is sent |
| 9d. With the caret in the second param, press Alt+Up | That row moves up |
| 10. Settings: turn off Follow redirects. Send `HTTP/redirect/1` | `302`. With it on, `200` |
| 11. Send `EXPIRED/get` | "The server's certificate isn't trusted" |
| 12. Turn off Verify the server's certificate, and send again | `200`, and "TLS not verified" beside Send |
| 13. Type `http://{{host}}/` and send | "The variable host has no value". Nothing is sent |
| 14. Copy the command below this table and paste it into the URL | It becomes a PUT. The body has three lines |
| 15. Type `curl HTTP/get` into the URL by hand | It stays as you type it |
| 16. Paste `curl HTTP/anything -H @secret.txt`, then press Send | "The cURL command needs a file", with the option `-H`. Nothing is sent |
| 17. Send `HTTP/anything?a&&b` | The URL in the response has `a&&b` |
| 18. Drag the edge below the request to the bottom of the window | It stops while there is room for the response |
| 19. Click between two letters of the URL, and type | The caret is between them, and the text goes there (Issue: #148) |
| 20. Drag over the URL, also to the left and past its ends. Then double-click a word and drag | The text is selected, the second time by whole words |
| 21. Press Ctrl+Left and Ctrl+Right, then the same with Shift. On macOS, use Option | The caret moves by word. With Shift, it selects |
| 22. Open the menu of methods, or the one of environments, and click somewhere else | The menu closes, and the click does nothing else (Issue: #153) |

```sh
curl -X PUT 'HTTP/anything' \
  -d '{
  "a": 1
}'
```

It passes when every step matches.

## Checked

Automated tests on Linux:

- The URL and table follow each other, and a param is sent and encoded once.
- A path variable gets and loses its row with the URL, keeps its value while its name is typed, and is sent encoded once, also to the Go test server.
- Every kind of saved request is the same after it was opened and saved, also the parts that can't be edited here. Every text had
  line breaks, tabs and invisible characters: names, descriptions, scripts, params, headers, form fields, auth, bodies and GraphQL.
- Editing one field keeps the line breaks of the others. A setting saved as `true` stays `true`.
- Enter sends from the method and URL fields only, and presses the button that has the focus elsewhere. Alt with an arrow key moves the
  row that has the focus.
- Only pasted cURL is converted. It is read from the clipboard, so its body keeps its line breaks, and the name, description and
  scripts of the request stay. The system's clipboard was replaced for this test.
- cURL commands with `-F f=<`, `-H @`, `-b` and `--data-urlencode` files, or several files in one body, aren't sent.
- Form, URL-encoded, raw, params, API key and basic auth arrive at the Go test server as edited.
- A redirect to another scheme, host or port drops `Authorization`, `Cookie` and the API key's header. More than 10 redirects, or one to a `file:` URL, fails.
- A bad certificate is accepted only when verification is off for that request.
- A raw body is saved byte for byte as it was opened, in every format, with line breaks, tabs and characters that can't be seen.
- A cut or paste in the raw body marks its own tab as edited, also when another tab is shown right after it. The system's
  clipboard was replaced for this test.
- Every section was drawn with the real renderer and looked at.

Not checked: the steps above by a person, using it with only the keyboard, a screen reader, macOS and Windows.

## Known problems

- The raw body has the limits of the [code editor](code-editor.md), such as `{{variables}}` outside quotes being shown as a mistake.
- The HTTP version can't be edited yet. What a saved request has is kept.
- A credential typed in the Headers table under a name other than `Authorization` or `Cookie` is sent on when a redirect goes to another host. The API key type is safe.
- A path variable without a value or description is sent as it is written, such as `/users/:id`, and isn't saved. One with only a description is sent as an empty text.
- A `:name` that comes from a variable, such as `{{base}}` with `/users/:id` in it, has no row.
- When several path variables change in one edit, or a URL is pasted, only those with the same names keep their values.
- A field shows one line. A text with line breaks is kept while it isn't edited, and becomes one line once it is. Raw bodies don't
  have this limit.
- In a URL that was edited, `?flag` is sent as `?flag=`. When a param has a description, empty parts such as in `?a&&b` are left out.
- A cURL command that needs a file in a way that Vectra can't send stays in the URL field. See [Files in a body](body-files.md).
- Other notes from a pasted cURL command, such as options that Vectra ignores, aren't shown. A command with a binary body stays as text.
- Generated headers are listed, but can't be switched off.
- Dragging doesn't scroll a long text while the pointer rests past the end of the field. It goes on when the pointer moves.
- A field with more than 4,096 bytes, or with text that is written from right to left, has no dragging, and its caret can be beside its letter.
- The actions of a row in the sidebar lie in the list, not over it, so a click elsewhere doesn't close them. **More** or Escape does.

## Where it lives

- `vectra-app/editor/request_editor.blood`: the state. `params.blood`: the URL and table. `view.blood`: what is drawn.
- `vectra-app/tabs/clipboard.blood`: gives the tabs the system's clipboard. `pasted_curl.blood`: turns cURL into a request.
- `vectra/prepare_request.blood`: what is sent. `vectra/curl/redirect.blood`: redirects.
