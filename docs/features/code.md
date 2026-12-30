# Request as code

Shows the request of the open tab as code for another program: cURL, JavaScript (fetch), Python (requests), Go (net/http) or plain HTTP. Issue: #94.

## Try it

| Step | What you should see |
|---|---|
| 1. Write a request with a query, a header and a JSON body, and press **Code** beside **Cookies** | A cURL command |
| 2. Press **JavaScript**, **Python**, **Go** and **HTTP** | The same request each time |
| 3. Pick **Python**, press **Copy**, paste it into a file, and run it | The same answer as in Vectra |
| 4. Use a secret variable in a header, and press **Code** | `{{name}}`, never the value |
| 5. Use basic auth with a secret password | A note that the header holds the name in base64 |
| 6. Pick a file as the body, and press **Code**, then **Go** | cURL names the file. Go says that it can't be written yet |
| 7. `echo 'curl https://example.com -d hi' \| build/vectra-cli to-code - --language go` | A Go program |

It passes when every step matches. Steps 1 to 4 also work with only Tab, Enter and Space.

## How it works

- Variables are filled in, except secret ones. The code has what the tab has now, saved or not.
- Scripts, kept cookies and the largest response size aren't in it. Notes below the code say what else is different, such as a certificate check that `fetch` can't turn off.
- A quote or line break in a request can't end a text of the code. Characters that could hide or reorder code are written as `\u202e`.
- The URL is written so that each program reads it as Vectra does: with a scheme, without `..`, and for `fetch` with the user in a header. A URL that other programs could take for another host, such as
  `http://a.com\@b.com`, is refused.
- An agent has the tool `to-code`. It doesn't send anything.

## Checked

- `scripts/test_code.py` runs the cURL, JavaScript, Python and Go code against the test server with six requests, and compares the method, URL, body and headers with what Vectra sends. One has quotes, backslashes, `$`, line breaks, an emoji and invisible characters.
- By hand: about 1,800 random requests with odd methods, headers, URLs and bodies, against a server that records every byte. None became code.
- Automated tests for secrets, invalid headers and every note. Pictures in both themes.
- **Not checked:** the steps above by a person (a script did them in the installed program), a browser, a screen reader, macOS and Windows.

## Known problems

- Programs write some characters of a URL in another way, such as `%7C` for `|`, and some leave out a `?` without a query. That means the same to most servers.
- `fetch` in Node adds `Cache-Control` when there is a header such as `If-None-Match`. Go sends an empty `Host` if the header `Host` isn't a valid name.
- Bodies with files work only in cURL, and there only when the body is one file.
- A tab with a WebSocket URL has no useful code.
- cURL code is for a Unix shell, not for Windows' `cmd`. On Windows, `curl` also changes characters outside of the system's language, such as emoji.
- Before some version of libcurl, Vectra sends `%2e%2e` in a path as it is. The code for Python and Go always resolves it, like newer versions do.

## Where it lives

`vectra/request_code.blood` writes the code, and `vectra/curl_command.blood` the cURL command. `draw_code` in `vectra-app/library/view.blood` shows it.
