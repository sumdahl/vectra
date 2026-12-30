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
| 8. Send step 5 again and close the window | It asks because the URL isn't saved. "Save and quit" saves it first. After "Quit without saving", the program ends within a second |
| 9. Send `HTTP/vectra/json?size=10485760` | All of it, formatted. See [Response viewer](viewer.md) |
| 10. Send `https://expired.badssl.com` (needs internet) | "The server's certificate isn't trusted" |

## Checked

Automated tests on Linux, most against the Go test server:

- Status, headers in order with duplicates, body, and HTTP/1.1 and HTTP/2.
- The method, headers and body arrive as written. libcurl's own `Accept`, `Content-Type` and `Expect` aren't added.
- Unknown host, refused connection, bad URL, `file:` URL, each kind of bad certificate, a closed connection and a cut-off body.
- A timeout names its phase. A body over the limit stops the download. A redirect is followed only when the request asks for it.
- Cancelling a stalled send takes less than 100 ms. Stopping 16 stalled sends takes less than a second.
- During a DNS lookup that takes 6 seconds, the time limit, cancelling, and closing the window with stalled sends each work within a
  second. This test only runs on Linux, and fails without the fix. By hand, a memory checker found no error in the C code when
  lookups ended after their sends, with libcurl 8.23 and 8.5.
- With 2 processors, 8 slow requests, 2 event streams and 2 gRPC calls that wait hold up no other request, no save and no Cancel. This and
  waiting for more requests than there are processors aren't checked on Windows.
- A `Host` header isn't sent on to another host after a redirect. A header value of only spaces is sent as an empty one.
- A send that waits for a free worker says "Waiting".
- 1,000 sends leave no open files behind. A header value with a line break is refused.
- The window handles input during a stalled send, and a cancelled send's result never replaces a newer one.
- A URL that isn't valid is shown as it was typed, without the values of its variables.
- Every state was drawn with the real renderer and looked at: `./scripts/screens.sh`.

Not checked: the steps above by a person, proxies, HTTP/3, IPv6 servers, very slow networks, macOS and Windows windows.

## Known problems

- "Couldn't find the host" and libcurl's own messages show the host with its variables filled in, so a secret variable used there is shown.
- Every send opens a new connection, so that nothing of one request can have a part in another. Only a [load test](load-test.md) keeps them.
- A URL without `http://` or `https://` is sent as `http://`, which is libcurl's choice.
- 16 requests run at once, of which 8 can be [event streams](events.md). Others wait their turn, and their time limit starts when they are sent.
- A DNS lookup can't be stopped. After a cancelled send, its thread stays in the background until the system gives up.
- On Windows, requests, streams and calls that wait each take one of the places that Vectra has for work, about one for each processor. With few processors, many slow ones hold up
  other requests and saves.
- On macOS, nothing can be sent while Vectra has about 1,000 files and connections open. The system's libcurl can't do it.
- `Transport.Memory` ignores `timeout` and `max_body`. Prepare `.TimedOut` or `.BodyTooLarge` with `fail_with` instead.

## Where it lives

- `vectra-app/shell.blood`: the window's state, messages and layout.
- `vectra-app/sending/sender.blood`: the worker threads. `exchange.blood`: the states and their words.
- `vectra/transport.blood`: the contract. `vectra/curl/transport.blood`: the decisions about libcurl. `shim.c` only calls it.
