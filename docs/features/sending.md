# Sending

Type a URL, send a GET, and see the response or a precise problem, while the window stays responsive. Issues: #3, #4, #6.

## Try it

Start the test server in one terminal: `cd testserver && go run .`. Copy the address after `"http"`, called `HTTP` below. Then run
`blood run vectra_app.main` in another.

| Step | What you should see |
|---|---|
| 1. Type `HTTP/get` and press Enter | A green `200 OK`, the time, the size and JSON text |
| 2. Send `HTTP/status/500` | A red `500 Internal Server Error`, and "The response has no body" |
| 3. Send `http://no-such-host.invalid` | "Couldn't find the host no-such-host.invalid", with no status |
| 4. Send `http://127.0.0.1:1` | "Couldn't connect to the server" |
| 5. Send `HTTP/vectra/stall/headers` | The time counts up, and Send has become Cancel in the same place |
| 6. While it runs, edit the URL | Typing isn't slowed down |
| 7. Press Cancel | "Cancelled after ..." at once |
| 8. Send step 5 again and close the window | The program ends within a second |
| 9. Send `HTTP/vectra/json?size=10485760` | The first 100 KB, with a notice that the body is cut |
| 10. Send `https://expired.badssl.com` (needs internet) | "The server's certificate isn't trusted" |

## Checked

Automated tests on Linux, most against the Go test server:

- Status, headers in order with duplicates, body, and HTTP/1.1 and HTTP/2.
- The method, headers and body arrive as written. libcurl's own `Accept`, `Content-Type` and `Expect` aren't added.
- Unknown host, refused connection, bad URL, `file:` URL, each kind of bad certificate, a closed connection and a cut-off body.
- A timeout names its phase. A body over the limit stops the download. A redirect is returned, not followed.
- Cancelling a stalled send takes less than 100 ms. Stopping 16 stalled sends takes less than a second.
- 1,000 sends leave no open files behind. A header value with a line break is refused.
- The window handles input during a stalled send, and a cancelled send's result never replaces a newer one.
- Every state was drawn with the real renderer and looked at: `./scripts/screens.sh`.

Not checked: the steps above by hand, proxies, HTTP/3, IPv6 servers, very slow networks, macOS and Windows windows.

## Known problems

- Only GET, with headers but no body yet. The network layer already supports the rest.
- The body is plain text without colours, and can't be selected or copied yet. #7 replaces it.
- Every send opens a new connection, so repeated requests to one host aren't as fast as they could be.
- A URL without `http://` or `https://` is sent as `http://`, which is libcurl's choice.
- Eight requests run at once. Others wait their turn.
- `Transport.Memory` ignores `timeout` and `max_body`. Prepare `.TimedOut` or `.BodyTooLarge` with `fail_with` instead.

## Where it lives

- `vectra-app/shell.blood`: the window's state, messages and layout.
- `vectra-app/sending/sender.blood`: the worker threads. `exchange.blood`: the states and their words.
- `vectra/transport.blood`: the contract. `vectra/curl/transport.blood`: the decisions about libcurl. `shim.c` only calls it.
