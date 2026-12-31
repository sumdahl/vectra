# Server-sent events and streams

Shows each event of a `text/event-stream` response when it arrives. This page also has the rules that gRPC streams share. Issue: #101.

## Try it

Start the [test server](../../testserver/README.md) with `cd testserver && go run .`. `HTTP` below is its `http` address. In another terminal, run
`blood run vectra_app.main`.

| Step | What you should see |
|---|---|
| 1. Send `HTTP/vectra/events?count=0&every=1000` | "Receiving", and one more event each second, the newest first. Each has its type and id, its data, its size and the time |
| 2. Press an event, or use Tab and the arrow keys | All of it on the right, with its type, id and time. It stays picked while others arrive |
| 3. Open Headers, and then Body again | The headers are there while the stream goes on |
| 4. Press Cancel | "Stopped by you" at once. The events stay |
| 5. Send `HTTP/vectra/events?count=3` | "Ended by the server", and 3 events |
| 6. Send `HTTP/vectra/events/cut` | "Broke off" with the reason, and the 2 events before it |
| 7. Send `HTTP/vectra/events?count=0`, and scroll the list and type a URL in another tab | Nothing freezes. It says how many older events were dropped |
| 8. Close that tab | `curl HTTP/vectra/events/open` prints 0 |
| 9. Send `HTTP/vectra/events?count=2&every=3000` with a timeout of 1000 ms in Settings | Both events. The timeout counts only until the stream begins |
| 10. Open the Assistant while a stream runs, tick **Attach the response**, and ask about it | It knows the newest events |
| 11. Run `vectra-cli send "HTTP/vectra/events?count=0&every=100" --count 5` | 5 events, a note that it stopped, and exit code 0 |
| 12. Run it with `--seconds 2` instead of `--count 5` | It ends after 2 seconds with what arrived |
| 13. Run `vectra-cli send HTTP/vectra/events/cut; echo $?` | 2 events, the reason, and 1 |

For gRPC streams, see steps 18 to 22 of [gRPC](grpc.md).

## How it works, and why

- **The headers of the response decide**, not the request. A response of any other type takes the same way as before.
- Events are read as the HTML standard says. An event without its empty line at the end isn't one. **One difference:** an id may have 1 KB. Every later event
  has the last id too, so a longer one could fill the memory. An event may have 16 MB. Beyond either, the stream breaks off.
- **Memory.** The kept start of the stream has a limit too, also when a server sends only comments. The list keeps 10,000 entries or about 32 MB, and drops the oldest. When 2,000 events or 4 MB wait for the window, Vectra stops
  reading, and the server has to wait.
- **Secrets in many values.** An agent's answer is searched for a secret that is spread over several events. After 500,000 values, or in an event whose values
  would take more than 256 MB, nobody looked, so that event is hidden from the agent as a whole.
- **Time.** In the window, a stream has no time limit after it began, because you see it and can stop it. An open gRPC call is the same.
- **8 streams** can be open at once, of 16 sends. A ninth says so, so that streams never keep normal requests waiting.
- `vectra-cli` stops after 1,000 events or 30 seconds, and an agent after 100 events or 30 seconds. They can ask for other limits; an agent for at most
  10,000 events and 300 seconds. At a limit it worked, so the exit code is 0. When the stream broke off, it is 1.
- Scripts after a response run when the stream ended, with its body. In the window they get the first 1 MB. After Cancel they don't run.

### One operation for both

`Transport.converse` sends a request and tells what happens meanwhile. After the headers, the caller chooses between a normal response and one in
pieces, and it can send more of the body. Server-sent events and gRPC both use it. `Sockets`, the one for WebSocket, didn't fit: it gives raw bytes after its own
handshake, so it has no HTTP/2, compression, cookies, redirects or digest, and it can't become a normal response when the headers say so.

It goes through the same layers as `send`: OAuth adds its token, the assistant asks first, and the rules for hosts and files count. The assistant can't
send messages one by one, because you couldn't see them before.

### Secrets that are spread over events

A server can send `{"delta": "sec"}` and then `{"delta": "ret"}`. Neither has the secret, but an agent could join them. So Vectra joins the data of all events
in their order, once for each type of event, and once for each place in their JSON. When a secret is in the joined text, every event with a part of it is
replaced as a whole by `[hidden: it has a part of {{name}}]`. The first half or more of a secret at the very end is hidden too, because the stream may have been
stopped there. So is the last half or more at the very start, because older events may be left out. The same counts for gRPC messages, and for events that you attach for the assistant. The window and `vectra-cli` in a shell hide nothing.

## Checked

Automated tests on Linux:

- The examples of the standard, all three ends of lines, and 400 random streams that are cut at random bytes.
- Against the Go test server: normal, slow, cut, broken and endless streams, each byte alone, and Cancel with the next answer in less than 200 ms.
- During endless streams, with small and with large events, each turn of the window with its drawing took less than 100 ms, and the list stayed in its limits.
- With the real `vectra-cli` and its MCP server: both limits, exit codes, and a secret and a new token that were each spread over two events.
- A normal response takes as long as before: 5 ms for a small one and 270 ms for 90 MB, with the program before and after this change, 15 times each.
- Pictures of every state in both themes and in a narrow window were looked at.

Not checked: the steps above by a person (a script did them in the installed program), a screen reader, compressed streams, streams of real companies, streams that are open for hours, macOS and Windows.

## Known problems

- Vectra doesn't connect again when a stream ends, and leaves `retry` out. To go on, set the header `Last-Event-ID` yourself.
- The events of a stream can't be saved to a file or copied together, only one at a time. They can't be searched together either.
- A secret that is spread in another way isn't found, such as in turns over two places in the JSON, or backwards. An event is also hidden when it only
  happens to complete a secret.
- An agent and `vectra-cli` get the events at the end, not one by one.
- The collection runner and `run` stop a stream after 1,000 events or 30 seconds, and this can't be changed.

## Where it lives

- `vectra/event_stream.blood`: reads events, and follows a stream to its limits. `vectra/spread_secrets.blood`: hides spread secrets
- `vectra/transport.blood`: `converse`. `vectra/curl/transport.blood`: how libcurl does it
- `vectra-app/events/event_session.blood`: the events of a tab. `vectra-app/socket/log.blood`: the list
- `vectra-app/sending/sender.blood`: the threads. `backlog.blood`: when they stop reading
- `testserver/events.go` and `scripts/test_streams.py`
