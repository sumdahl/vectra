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

Every address has all [`go-httpbin`](https://github.com/mccutchen/go-httpbin) endpoints, and these:

| Path | Response |
|---|---|
| `/vectra/stall/headers` | Never answers |
| `/vectra/stall/body` | Sends part of the body, then nothing |
| `/vectra/close` | Closes without answering. HTTP/1.1 only |
| `/vectra/cut` | Closes in the middle of the body. HTTP/1.1 only |
| `/vectra/malformed` | Sends something that isn't HTTP. HTTP/1.1 only |
| `/vectra/duplicate-headers` | Sends `X-Twice` two times |
| `/vectra/json?size=10485760` | Valid JSON of exactly that many bytes, up to 100 MB. Add `&line=single` for one line |
| `POST /graphql` | A small GraphQL API with users and posts. `{ broken }` fails with status 200 |
| `POST /graphql/private` | The same, with the header `Authorization: Bearer graphql-token` |
| `POST /graphql/hidden` | The same, but it doesn't tell its schema |
| `POST /graphql/large` | Answers every query with a schema of 5,000 types |

Run the tests with `go test ./...`.
