# Sending

Sends a request with libcurl and returns the response with timings, or a precise failure. Issues: #3, #4.

## Try it

It has no screen until #6. Run `./scripts/test-network.sh`: it starts the test server, and every test passes.

## Checked

Automated tests on Linux, against the Go test server:

- Status, headers in order with duplicates, body, and HTTP/1.1 and HTTP/2.
- The method, headers and body arrive as written. libcurl's own `Accept`, `Content-Type` and `Expect` aren't added.
- Unknown host, refused connection, bad URL, `file:` URL, each kind of bad certificate, a closed connection and a cut-off body.
- A timeout names its phase. A body over the limit stops the download. A redirect is returned, not followed.
- Cancelling a stalled send takes less than 100 ms. Two sends at once don't affect each other.
- 1,000 sends leave no open files behind.
- A header value with a line break is refused, so it can't add another header.

Not checked: proxies, HTTP/3, IPv6 servers, very slow networks.

## Known problems

- Every send opens a new connection, so repeated requests to one host aren't as fast as they could be.
- A response is kept in memory. Its largest size is 100 MB by default.
- A URL without `http://` or `https://` is sent as `http://`, which is libcurl's choice.
- libcurl still adds `Host`, and `Content-Length` when there is a body. The interface should show both.
- `Transport.Memory` ignores `timeout` and `max_body`. Prepare `.TimedOut` or `.BodyTooLarge` with `fail_with` instead.

## Where it lives

`vectra/transport.blood` has the contract, and `vectra/transport_memory.blood` the version for tests. In `vectra/curl`,
`transport.blood` makes the decisions and `shim.c` only calls libcurl.
