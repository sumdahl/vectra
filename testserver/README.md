# Test server

Behaves like real APIs, good and bad, to test Vectra against something that shares no code with it. It never ships with
Vectra.

```sh
cd testserver
go run .
```

It prints one line of JSON with its addresses and the certificate to trust, and stops when its input closes (Ctrl+D). It listens
only on this computer, on free ports.

| Address | What it is |
|---|---|
| `http` | Plain HTTP/1.1 |
| `https` | TLS 1.2 or 1.3, HTTP/2 or HTTP/1.1 |
| `tls12`, `tls13` | Only that TLS version |
| `expired`, `untrusted`, `wrong_host` | A bad certificate, for the reason in its name |
| `mutual`, `mutual_grpc` | Like `https` and `grpcs`, but only for a client with a certificate. `client` has one, made at each start: as PEM, with a locked key, and as a P12 file in base64, with their `password` |
| `asks` | Takes the same certificate, and also clients without one |
| `grpc`, `grpcs` | gRPC's own `grpc.testing.TestService`, without and with TLS. It answers reflection. The paths below aren't there |
| `streams` | HTTP/2 without TLS. Answers gRPC calls to `/vectra.test.Streams/`: `Endless`, `Cut` in the middle of the second message, and `Broken`, whose second message says that it is compressed. Every message is `message Item { string text = 1; }`. It has none of the paths below |

Every other address has all [`go-httpbin`](https://github.com/mccutchen/go-httpbin) endpoints, and these:

| Path | Response |
|---|---|
| `/vectra/stall/headers` | Never answers |
| `/vectra/stall/body` | Sends part of the body, then nothing |
| `/vectra/close` | Closes without answering. HTTP/1.1 only |
| `/vectra/close/second?name=a` | How many requests came for that name. Closes without answering at the second request on a connection. HTTP/1.1 only |
| `/vectra/close/idle` | Answers `ok`, and closes the connection 20 ms later without having said so. HTTP/1.1 only |
| `/vectra/hang?name=a&after=200` | Answers that many requests for the name after 5 ms each, and never answers a later one |
| `/vectra/cut` | Closes in the middle of the body. HTTP/1.1 only |
| `/vectra/malformed` | Sends something that isn't HTTP. HTTP/1.1 only |
| `/vectra/client` | Who the client's certificate is for. Empty without one. It also returns the address that the request came from |
| `/vectra/duplicate-headers` | Sends `X-Twice` two times |
| `/vectra/json?size=10485760` | Valid JSON of exactly that many bytes, up to 100 MB. Add `&line=single` for one line |
| `/vectra/events?count=3` | Server-sent events. `count=0` never ends. `every=100` waits that many ms after each, `size=1000` makes them longer, `end=cr` or `end=crlf` changes the ends of lines, and `bytes=1` sends each byte alone |
| `/vectra/events/cut` | Two events, and a part of the third |
| `/vectra/events/broken` | One event, and then something that isn't HTTP. HTTP/1.1 only |
| `/vectra/events/split?value=x` | Sends the value, or else the token it got, with one half in each of two events. With `&open=1` it doesn't end |
| `/vectra/events/open?name=x` | How many streams of `/vectra/events` with the same `?name=` are open now |
| `/vectra/ws/headers` | WebSocket. Its first message holds the request it got, as JSON |
| `/vectra/ws/flood?count=10000` | WebSocket. Sends that many messages as fast as it can |
| `/vectra/ws/large?size=1000` | WebSocket. Sends one binary message of that many bytes, up to 64 MB |
| `/vectra/ws/close?code=4001&reason=bye` | WebSocket. Says "almost done", then closes with this code and reason |
| `/vectra/ws/cut` | WebSocket. Stops in the middle of its second message |
| `/vectra/ws/broken` | WebSocket. Sends a frame of an unknown type. `/vectra/ws/reaction` tells how the last client answered it |
| `/vectra/ws/ping` | WebSocket. Pings in the middle of a message, and ends the message with the answer |
| `/vectra/ws/deaf` | WebSocket. Never reads |
| `/vectra/ws/wrong-key` | Accepts a WebSocket with the wrong key |
| `/vectra/ws/open?name=x` | How many of these connections with the same `?name=` are open now |
| `POST /graphql` | A small GraphQL API with users and posts. `{ broken }` fails with status 200 |
| `POST /graphql/private` | The same, with the header `Authorization: Bearer graphql-token` |
| `POST /graphql/hidden` | The same, but it doesn't tell its schema |
| `POST /graphql/large` | Answers every query with a schema of 5,000 types |
| `POST /vectra/oauth/token?seconds=3600` | OAuth 2.0 tokens that live that long. The client is `vectra app` with `s:e+c%ret`, and the user is `ann` with `p&w ü`. A refresh token works once |
| `/vectra/oauth/authorize` | A login page where the user has already said yes, or no with `?deny=1` |
| `/vectra/oauth/api` | Needs a token, and repeats it in its answer |
| `/vectra/oauth/given?scope=x` | How many tokens were given for this scope |
| `/vectra/signed/aws` | Checks an AWS signature with the AWS SDK for Go. The access key is `AKIDVECTRA`, the secret key `aws/s3cret+key`, and the session token `session/t0ken+=` if there is one. Any region and service. Also a WebSocket, as the next two |
| `/vectra/signed/jwt` | Checks a JWT with HS256, HS384 or HS512 and the secret `jwt s3cret ü`, after `Bearer` or in `?token=`. gRPC's `UnaryCall` needs one too when it gets the metadata `needs: jwt` |
| `/vectra/signed/oauth1` | Checks an OAuth 1.0 signature. The consumer is `vectra app` with `c&s%ret`, and the token `t0ken/1` with `t&s ü`, or none |
| `/vectra/mcp` | An MCP server of the official Go SDK, for every version. It has 7 tools, 3 prompts, 3 resources and a template, with 2 on each page. `/vectra/mcp/legacy` only knows the versions with a session, and `/vectra/mcp/modern` only `2026-07-28` |
| `/vectra/mcp/running?name=x` | How many calls of the tool `slow` with this name are running |
| `/vectra/mcp/asks` | An MCP server whose tool `ask` asks its client for a completion, and answers with what the client said |
| `/vectra/seen/{name}` | Asks for a digest login each time. With `?to=URL` it redirects those that log in. `/vectra/seen/{name}/all` tells every `Authorization` and body it got |

Run the tests with `go test ./...`.
