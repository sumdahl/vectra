# WebSocket

Connect to a WebSocket server, send and receive messages, and read them in a log. Issues: #43, #152.

## Try it

Start the test server with `cd testserver && go run .`, and copy its `http` address. Below, `ADDRESS` is that address without
`http://`. In another terminal, run `blood run vectra_app.main`.

1. Type `http://ADDRESS/websocket/echo` in the URL, and pick WebSocket in the menu of methods. The URL now starts with `ws://`, and
   the tab says `WS`. You can also type `ws://` yourself. The button says "Connect". Press Enter. The badge says "Connected", and the
   log has a line for it.
2. Type `hello` in the message and press Ctrl+Enter, or "Send message". The log shows it going out and coming back, each with
   its size and time.
3. Choose Hex, type `00 ff`, and send it. The log shows `00ff` twice, 2 B each. Type `0` and send it. Vectra says that it isn't
   hex, and sends nothing.
4. Click a message in the log. All of it appears on the right. JSON is formatted, and binary is shown as hex.
5. Press "Disconnect". The badge says "Disconnected".
6. Connect to `ws://ADDRESS/vectra/ws/close?code=4001&reason=bye`. The badge says "Closed by the server", with "Code 4001: bye".
7. Connect to `ws://ADDRESS/vectra/ws/cut`. The badge says "Connection failed", and a box says that the connection was lost.
8. Connect to `ws://ADDRESS/status/403`. Vectra says that the server answered 403 Forbidden.
9. In Authorization, choose Bearer token and type `abc`. Connect to `ws://ADDRESS/vectra/ws/headers`. The first message shows
   the request as the server got it, with `Bearer abc`.
10. Connect to `ws://ADDRESS/vectra/ws/flood?count=20000`. Scroll the log and type a message while they arrive. Nothing freezes,
    and at the end Vectra says how many older messages it dropped.
11. While connected, close the tab. `curl http://ADDRESS/vectra/ws/open` prints 0.
12. Connect to the `untrusted` address, with `wss://` instead of `https://`, and the path `/vectra/ws/headers`. Vectra refuses
    the certificate. Switch off "Verify the server's certificate" in Settings, and it connects.

## How it works, and why

libcurl opens the connection, and Vectra speaks the WebSocket protocol itself.

| Way | Why, or why not |
|---|---|
| libcurl's own WebSocket functions | Not in the libcurl of Ubuntu 24.04: its 8.5.0 has no `ws` protocol. They were experimental, and off by default, before 8.11. Vectra supports libcurl from 7.87 |
| Blood's `http` package | It needs access to the network, files and processes. It connects with Blood's own TLS, which its authors call unaudited and not for production |
| **libcurl for the connection, and the protocol in Blood** | Certificates, TLS and proxies are the same code as for HTTP. The option that it needs, `CURLOPT_CONNECT_ONLY`, is old and in every build |

The protocol is in the `vectra` package. It has no network access, so every rule is tested with plain bytes.

- **Credentials.** The handshake sends the request's headers, params, variables and auth, with the same checks as for HTTP. A
  redirect is never followed, so nothing goes to another host. A user and password in the URL are sent as basic auth.
- **Secrets.** When a message uses a secret variable, the log shows the variable's name and not its value.
- **Limits.** A message can have up to 16 MB, also one that comes in parts. The log keeps 10,000 messages and 32 MB, and says how
  many it dropped. Up to 8 connections can be open.
- **A fast server** has to wait. When the window is behind by 2,000 messages or 4 MB, Vectra stops reading.
- **Time limit.** The timeout in Settings is for connecting only.

### WebSocket in the menu of methods

A request is a WebSocket when its URL starts with `ws://` or `wss://`. Nothing else is saved. Picking WebSocket changes only the
start of the URL, and picking a method, gRPC or MCP turns it back:

| URL | After picking WebSocket | After picking a method again |
|---|---|---|
| `http://a.test/x` | `ws://a.test/x` | `http://a.test/x` |
| `https://a.test/x` | `wss://a.test/x` | `https://a.test/x` |
| `a.test/x` | `wss://a.test/x` | `a.test/x` |
| `{{base}}/x` | `wss://{{base}}/x` | `{{base}}/x` |

In the last two, `wss://` goes away again only while the tab stays open and the host is the same. Otherwise it becomes `https://`.

## Checked

On Linux with libcurl 8.23.0:

- The protocol, with bytes cut at every place, messages in parts, wrong frames, wrong lengths, invalid text and pings.
- Against the Go test server: echo over `ws` and `wss` with TLS 1.2 and 1.3, headers and credentials, each way that a connection
  can fail to open or end, bad certificates, a redirect, the largest message, 10,000 messages in order, and a server that never
  reads.
- In the window's tests: connecting, sending, disconnecting, closing the tab, and closing the window with 8 connections in under
  a second. With 10,000 quick messages, the slowest turn with a drawn frame took about 4 ms. The test allows 100 ms.
- The C code with AddressSanitizer, on libcurl 8.23.0 and 8.5.0. The 8.5.0 was built without TLS and WebSocket support.
- Pictures of an open, closed, lost and refused connection, in the dark theme, and an open one in the light theme.

Not checked: the steps above by a person (a script did them in the installed program), macOS, Windows, a proxy, a screen reader, a server on the internet, and how much
processor time an open connection uses while nothing happens.

## Known problems

- Picking WebSocket for `{{base}}/x` works only when the variable holds a host without `https://`. Otherwise the URL has two
  schemes, and doesn't connect. Remove `wss://` and give the variable a `wss://` address instead.
- When the scheme is in a variable, as in `{{socket}}/x`, Vectra connects, but the menu, the tab and the tree show the method.
- Picking WebSocket forgets the method that the request had. It is saved with GET, which opens every WebSocket.
- While a connection is open, the window looks for news about 33 times a second, also when nothing arrives.
- Messages aren't saved with the request. Closing a tab discards the message being written without asking.
- The body of the request isn't used, but its section is still shown.
- In a small window, there is no room for the log until you drag the line above it.
- Compression (`permessage-deflate`) isn't offered. Servers then send plain messages.
- The log can't be searched or saved to a file.
- The log's time is that of this computer when Vectra handled the message. A change to or from summer time shows only after
  connecting again.
- Pings and pongs aren't in the log.
- The command line and AI agents can't use WebSockets yet.
- If a server sends a secret back, the log shows it, like any other response.

## Where it lives

- `vectra/socket/`: the contract (`socket.blood`), the protocol (`wire.blood`) and the handshake (`handshake.blood`).
- `vectra/curl/socket.blood`: connections over libcurl. `vectra/curl/shim.c` has the C functions.
- `vectra-app/socket/`: the threads (`connector.blood`), the state of a tab's connection (`session.blood`), the log
  (`log.blood`) and the drawing (`draw.blood`).
- `testserver/sockets.go`: the servers for the tests.
