# AWS signatures, JWT and OAuth 1.0

Signs each request with a key, right before it is sent. The key itself never leaves. Issue: #109. [Client certificates](client-certificates.md) are in the same issue. RS256 and ES256 are still open.

## Try it

Start the [test server](../../testserver/README.md) and Vectra. `HTTP` is the `http` address that it prints.

| Step | What you should see |
|---|---|
| 1. Type `HTTP/vectra/signed/aws?b=2&a=1`. In Authorization, pick AWS Signature. Type the access key `AKIDVECTRA`, the secret key `aws/s3cret+key`, the region `eu-central-1` and the service `execute-api`. Press Send | `200 OK`, and `"ok":true` |
| 2. Pick POST, add a JSON body, and send. Then type the service `s3` and send | `200 OK` both times |
| 3. Type the session token `session/t0ken+=` and send | `200 OK`, and `"session":true` |
| 4. Change the secret key and send | `401`, with the signature that the AWS SDK expected |
| 5. Type `HTTP/vectra/signed/jwt`, pick JWT, and type the secret `jwt s3cret ü` and the payload `{"sub": "ann"}`. Send with HS256, HS384 and HS512 | `200 OK`, with the algorithm and the claims |
| 6. Pick Query param and send | `200 OK`. The URL field doesn't get the token |
| 7. Type the payload `sub` and send | "The JWT payload has to be a JSON object", and nothing is sent |
| 8. Type `HTTP/vectra/signed/oauth1`, pick OAuth 1.0, and type the consumer `vectra app` with `c&s%ret` and the token `t0ken/1` with `t&s ü`. Send with both methods | `200 OK` both times |
| 9. Send `HTTP/redirect-to?url=/vectra/signed/oauth1` with redirects on | `200 OK`. The second request has its own signature |
| 10. Change `HTTP` in the second address to `http://localhost:PORT`, with the server's port | `401`, "there is no OAuth header". No other site gets a signature |
| 11. Save the request in a collection, and look at its file | The secrets aren't there. With `{{secret}}` in the field, that name is |
| 12. Press Code | No key and no signature, and a note that says what is missing |
| 13. Export the collection to Postman, and import it again | The same settings, without the secrets. The export names what it left out |
| 14. Do steps 1 to 4 with only the keyboard | Everything can be reached |

## How it works

| Question | Answer |
|---|---|
| When is a request signed? | After variables, scripts, cookies and libcurl's reading of the URL, and before its first byte. So the signature is over the path and host as they are really sent. A redirect to the same site is signed again |
| What does AWS sign? | The method, path, query, headers and body, also a body with [files](body-files.md), which is read once for this and once more to send it. Not signed: cookies, `User-Agent` and others that programs on the way change |
| S3? | For services that start with `s3` or `aoss`, `X-Amz-Content-Sha256` is sent too. If you write that header yourself, such as `UNSIGNED-PAYLOAD`, yours counts. S3 also has its own rule for the path |
| What does JWT sign? | Only its own header and payload, not the request. Each request gets a new token |
| What does OAuth 1.0 sign? | The method, URL, query, and the fields of a URL-encoded form (RFC 5849) |
| An `Authorization` header of your own? | It wins, and nothing is signed. A JWT in the query is sent as well |
| Where do secrets go? | What you type goes to the private file of [secret values](storage.md). A `{{variable}}` stays in the collection. Vectra asks before a new host gets something made with one, as [with other secrets](secrets-and-hosts.md) |
| Agents and models? | They can use the login of a saved request, but not change it with variables. They see `{{token}}` instead of the signature or token, also when the API repeats it |

The algorithms are Blood's own HMAC and SHA-2. The rest is in Blood too, written after the documents of AWS and the RFCs 5849, 7515 and 7519.

WebSocket connections and gRPC calls can use all three. gRPC can't have a token in the URL.

### In a file

```toml
[auth]
type = "aws"
access_key = "AKIDEXAMPLE"
secret_key = "{{secret}}"
region = "eu-central-1"
service = "execute-api"
```

`session_token` is optional. The other two:

```toml
[auth]
type = "jwt"
algorithm = "HS256"
secret = "{{secret}}"
payload = "{\"sub\": \"ann\"}"
```

```toml
[auth]
type = "oauth1"
signature_method = "HMAC-SHA1"
consumer_key = "app"
consumer_secret = "{{secret}}"
token = "user"
token_secret = "{{token_secret}}"
```

A JWT can also have `secret_is_base64`, `header`, `place = "query"`, `prefix` and `param`. An older Vectra says that it can't load such a file, and leaves it as it is.

## Checked

On Linux, with automatic tests:

- AWS: the signing test suite that AWS publishes, and four examples of the S3 documentation. From the suite, two kinds of cases are left out: paths that aren't
  normalized for services other than S3, and a session token that is added after signing.
- JWT: the example of RFC 7515, and HS384 and HS512 against Python's `hmac`. OAuth 1.0: the examples in sections 1.2 and 3.4.1 of RFC 5849. The signature printed in its
  section 3.1 doesn't fit the text that it is said to sign, so it isn't used.
- Against the Go test server, which checks with the AWS SDK for Go, `golang-jwt` and `dghubble/oauth1`: queries, repeated and empty headers, a session token, a body, a form, a file of
  300 KB, HEAD, a path with dots, a host in capitals, HTTP and HTTPS, wrong secrets, and redirects to the same site and to others.
- WebSocket with all three. gRPC with a JWT.
- Collections with these logins, written and read, and exported to Postman and back, also with random texts.
- `vectra-cli` with `send`, `to-curl` and `mcp`. No output for an agent had a secret or a signature.
- Pictures of the forms: dark and wide, light and narrow.

**Not checked:** the steps above by a person (a script did them in the installed program), real AWS, a real OAuth 1.0 provider, Postman itself, gRPC with AWS or OAuth 1.0, a screen reader, macOS and Windows.

## Known problems

- AWS signs the whole body, so a gRPC call where you send messages one by one is refused with it.
- No RS256, ES256 or other JWT algorithm with a key pair, and no RSA-SHA1 for OAuth 1.0: Blood has no RSA and no ECDSA. An import with one becomes No Auth and is listed.
- AWS: no signature in the URL, no signing of single chunks, and no Signature Version 4A. Keys aren't read from `~/.aws`.
- JWT: there is no variable for the time, so `exp` and `iat` have to come from a script. The payload is one line in the window.
- OAuth 1.0: the fields only go into a header. There is no body hash, and Vectra doesn't get the token for you: `callback` and `verifier` aren't supported.
- A large body with files is read twice with AWS.
- `Accept-Encoding` and `Content-Length`, which libcurl adds, aren't signed. AWS doesn't ask for that.

## Where it lives

| File | What it has |
|---|---|
| `vectra/signing.blood` | What is signed, and helpers for both signatures |
| `vectra/aws_signature.blood`, `vectra/jwt.blood`, `vectra/oauth1.blood` | One kind each |
| `vectra/curl/transport.blood`, `vectra/curl/socket.blood` | When it happens: `add_jwt` before the URL is opened, `sign` after it |
| `vectra/postman_signing.blood` | Import from and export to Postman |
| `vectra-app/editor/signing_fields.blood` | The fields in the Authorization tab |
| `testserver/signing.go` | The server that checks |
