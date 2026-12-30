# Client certificates

Logs in to servers that let you in only with a certificate (mutual TLS). A collection has one for each host. Issue: #109.

## Try it

Start the [test server](../../testserver/README.md), and keep the line that it prints as `at.json`. Its certificates are new at every start. Make the files in the folder of
your workspace:

```sh
jq -r .client.certificate at.json > me.pem
jq -r .client.key at.json > me.key
jq -r .client.locked_key at.json > locked.key
jq -r .client.p12 at.json | base64 -d > me.p12
```

`MUTUAL`, `ASKS` and `GRPC` are the addresses `mutual`, `asks` and `mutual_grpc`. This computer doesn't know who signed the server's own certificate, so turn off "Verify
the server's certificate" in each request's Settings.

| Step | What you should see |
|---|---|
| 1. Save a request to `MUTUAL/vectra/client` in a collection, and send it | "There is a problem with the client certificate": the server needs one, and none is set up |
| 2. Open the collection's settings and press "Add a client certificate". Type the host of `MUTUAL` with its port, `me.pem` and `me.key`. Save and close | Nothing is read yet |
| 3. Send the request | Vectra asks whether it may log in to this address with these two files |
| 4. Press "Allow and log in" | `200 OK`, and `"client":"vectra client"` |
| 5. Send again | No question |
| 6. Type `locked.key` as the key's file, and send | It asks about the new file. Then the problem says to check the password |
| 7. Type the password `p4ss phrase`, save and send | `200 OK` |
| 8. Look at `collection.toml` | The host and the paths are there. The password isn't |
| 9. Use `me.p12` with the same password, and no key file | `200 OK`, after a question |
| 10. Send `MUTUAL/redirect-to?url=ASKS/vectra/client` with redirects on | `200 OK`, and `"client":""`. The other address got no certificate |
| 11. Change a byte of `me.p12` and send | It asks again, and says that the file changed |
| 12. Connect to `MUTUAL/vectra/ws/headers`, with `wss` | It connects |
| 13. Add the certificate for the host of `GRPC`. Make a gRPC request to it, fetch the methods, and call `EmptyCall` | A question first, then the methods and status OK |
| 14. Use `MUTUAL/vectra/oauth/token` as the token URL of an [OAuth 2.0](oauth.md) login, and send | The token server gets the certificate too |
| 15. Run `vectra-cli send-saved WORK "COLLECTION/REQUEST"` | It names the files and the flag `--allow-certificate HOST=FILE`. With the flag for each file, it works |
| 16. Type `*.example.com` as the host | A warning that this isn't one host |
| 17. Do steps 2 to 4 with only the keyboard | Everything can be reached |

## How it works

| Question | Answer |
|---|---|
| Which requests use it? | Those of the collection, to exactly this host and port, with `https` or `wss`. This also counts for the token server of an OAuth 2.0 login |
| Which files? | PEM: the certificate with its chain, and the key in the same file or in another one, also with a password. Or one `.p12` or `.pfx` file. Vectra looks at the content, not at the name. Up to 1 MB each |
| What does the server see? | The certificate, and a proof that you have the key. Never the key or the password |
| Who may use the files? | Vectra asks, as with [files in a body](body-files.md): for this collection, this host, and the files as they are now. The answer isn't kept in the workspace. So a collection that you pulled or imported can't make Vectra read a key, or show your certificate to another host |
| May an allowed key be sent as a body? | No, and the other way round. Both are separate answers |
| Redirects? | Another scheme, host or port gets no certificate, not even one that is set up for it |
| Where is the password? | What you type goes to the private file of [secret values](storage.md). A `{{variable}}` stays in the collection. It opens the key on this computer and goes nowhere, so Vectra doesn't ask which [host may get it](secrets-and-hosts.md) |
| The command line? | `send-saved`, `run`, `mcp` and `ask` have `--allow-certificate HOST=FILE`, once for each file. `--allow-file` doesn't count |
| Agents and models? | They can use one that you allowed, with the flag or in the window. The assistant's box says which host sees it before each request. They can't add or change one, and never see the password. One that changes the workspace's files can't take a certificate to another host |
| Something is wrong? | The request stops with the reason. It is never sent without the certificate that is set up |

libcurl does the TLS. Vectra reads the files and gives them to it from memory. It always sets a password, also an empty one, so that nothing asks on the terminal.

### On each system

Some TLS libraries accept a certificate from memory, and then connect without it and without an error. So Vectra looks at which one libcurl uses, and stops when it isn't one of these:

| TLS library | Where | What works |
|---|---|---|
| OpenSSL, also BoringSSL, AWS-LC and quictls | Most Linux systems | PEM and P12 |
| LibreSSL | The libcurl of macOS, and the one that `scripts/install_windows.sh` gets | PEM and P12 |
| Schannel | Another libcurl on Windows | Only `.p12` and `.pfx`. For PEM, a message says so |
| GnuTLS, Secure Transport, mbedTLS and others | libcurl with `CURL_SSL_BACKEND=secure-transport` on macOS, or a libcurl that you built | Nothing. A message names the library |

This comes from libcurl's documentation, and from its source code for 8.7.1.

### In a file

Only `collection.toml` can have them:

```toml
certificates = [
  { host = "api.example.com", certificate = "certs/me.pem", key = "~/keys/me.key", password = "{{phrase}}" },
  { host = "other.example.com:8443", certificate = "certs/me.p12" },
]
```

An older Vectra can't load a collection with this field.

## Checked

On Linux with OpenSSL, with automatic tests:

- Against the Go test server, whose TLS is Go's own: PEM in one file and in two, a key with a password, a P12 file, no certificate, and one for another port.
- A wrong or missing password, a key that is missing, an empty and a broken file: each stops the request, also at a server that would accept it without a certificate.
- Files that weren't allowed, that changed, that were allowed for a body or for another host, and an allowed key as a body.
- Redirects to another port and to the same address.
- WebSocket, gRPC with reflection, a response that is read while it arrives, and an OAuth 2.0 token server.
- `vectra-cli` with `send-saved`, `run` and `mcp`, without a terminal. No output had the password or the key.
- The settings and the questions in the window, with a prepared network. Collections written and read, and Postman's format in both directions.
- Pictures of the settings, the question and a problem: wide and narrow, dark and light.

**Not checked:** the steps above by a person (a script did them in the installed program), macOS, Windows and each TLS library other than OpenSSL, certificates of a real company, a P12 file with old encryption, Postman itself, and a screen reader.

## Known problems

- A host has to be written in full. There are no patterns such as `*.example.com`, and no variables in the host or the paths.
- Only collections have certificates. A request outside of one has none, and neither has `vectra-cli send` or `vectra-cli grpc`.
- A server with TLS 1.2 only says that the handshake failed when it wants a certificate, so Vectra can't name the reason there.
- Keys in a smart card, a keychain or the certificate store of the system aren't supported.
- New OpenSSL versions refuse P12 files with old encryption, such as RC2. The message then speaks of the password.
- In Postman's format, each request has its own certificate. An import takes them together for each host, and lists patterns and a second certificate for one host. An export
  puts each at the requests that go to its host, and lists the rest.

## Where it lives

| File | What it has |
|---|---|
| `vectra/client_certificates.blood` | Which certificate is for a URL, and the collection's file |
| `vectra/curl/certificate.blood` | Checks and reads the files, and knows the TLS libraries |
| `vectra/curl/shim.c` | `vectra_curl_use_certificate` gives them to libcurl |
| `vectra/postman_certificates.blood` | Import from and export to Postman |
| `vectra-app/library/certificates.blood` | The fields in the collection's settings |
| `vectra-app/scripts/trust.blood` | The question, and what is remembered |
| `testserver/clients.go` | The certificates and servers of the tests |
