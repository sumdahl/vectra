# OAuth 2.0 and digest

Gets a token from an authorization server, keeps it while Vectra runs, and puts it into the requests that it is for. Digest proves that you
know a password without sending it. Issue: #96.

## Try it

Start the [test server](../../testserver/README.md) and Vectra. `HTTP` is the `http` address that it prints. The client is `vectra app` with the secret
`s:e+c%ret`, and the user is `ann` with the password `p&w ü`.

| Step | What you should see |
|---|---|
| 1. Type `HTTP/vectra/oauth/api`. In Authorization, pick OAuth 2.0 and Client credentials. Type the token URL `HTTP/vectra/oauth/token`, the client and its secret | "There is no token yet. Send gets one by itself." |
| 2. Press Send | `200 OK`. The answer repeats the header that it got. Authorization now says "There is a token for 59 min." |
| 3. Send again, then open `HTTP/vectra/oauth/given?scope=` in another tab | The number of tokens given without a scope. It is 1 on a new server |
| 4. Press Get a new token, then Forget token | It gets another one, then there is none |
| 5. Change the secret and press Get token | "Couldn't get a token", with the server's reason. The secret isn't in it |
| 6. Pick Password, add the user, and add `?seconds=15` to the token URL. Send, wait 15 seconds, and send again | `200 OK` both times. Before the second send, it says that the token has ended |
| 7. Pick Authorization code, type the auth URL `HTTP/vectra/oauth/authorize`, and press Send | "This request needs a token" |
| 8. Press Get token | The whole address, and nothing opens yet |
| 9. Press Open in browser | The browser says that you can close the page. Vectra has a token, and Send works |
| 10. Press Get a new token, then Cancel | It stops at once. The address in the browser doesn't lead to Vectra any more |
| 11. Add `?deny=1` to the auth URL and log in | "The server says access_denied" |
| 12. Save the request in a collection, and look at its file | The client secret isn't there. With `{{secret}}` as the client secret, that name is |
| 13. Close and open Vectra, and open the request | The client secret is there, the token isn't |
| 14. Give the OAuth 2.0 settings to a folder, and let a request in it inherit | The request's Authorization tab shows the folder's token, with the same buttons |
| 15. Press Code | `Bearer YOUR_ACCESS_TOKEN`, and a note |
| 16. Pick Digest with `sam` and `pw`, and send `HTTP/digest-auth/auth/sam/pw/SHA-256`. Then the same with `MD5` | `200 OK`. With a wrong password, `401` |
| 17. Run `vectra-cli send-saved WORK "COLLECTION/REQUEST"` for a request with client credentials | The answer. It needs no window |
| 18. Do steps 1 to 5 with only the keyboard. In a low window, give the request more room first: go to the line above the answer with Tab, and move it with the arrow keys | Everything can be reached. Tab passes over fields that are scrolled out of sight, because Blood 0.0.26 doesn't scroll to them |

## How it works

| Question | Answer |
|---|---|
| Where is a token? | Only in memory, until Vectra or `vectra-cli` ends. After that you log in again. This is on purpose |
| Which requests get it? | Those with the same settings, all of them, to the same scheme, host and port as the request that asked. It is a header, and no redirect to another site gets it |
| When does Vectra get one? | Client credentials and password: at Send, or with Get token. Authorization code: only with Get token |
| Two requests at once? | One gets the token, and the others wait for it. If that fails, they fail with the same reason, so a wrong password is tried once |
| When is it too old? | 10 seconds before the time that the server gave. After a 401, the next send gets a new one. The request itself isn't sent twice |
| And then? | The refresh token is used if there is one. If the server refuses that, the password is used again, or you log in again |
| Where do secrets go? | A client secret, and a password for OAuth 2.0 or digest, go to the private file of [secret values](storage.md). A `{{variable}}` stays in the collection |

**The login in the browser** (RFC 6749, 7636 and 8252). Vectra listens on 127.0.0.1 only, on a free port or on the one in the redirect URI. It shows the
address first. It takes one answer, with the right path and a random `state`. Everything else gets an error page and doesn't end the login. PKCE with S256
is always used. No other program can listen on the same port, also on Windows, where Blood sets `SO_EXCLUSIVEADDRUSE` for every listener. It stops listening after the answer, at Cancel, when the tab closes, or after 10 minutes.

**The token server** gets the secrets without cookies, and Vectra follows no redirect from it. Its error text is shortened, and secrets in it are hidden.

**Without the certificate check.** A request with "Verify the server's certificate" off gets its token in the same way, and somebody between could have given that token. So
requests that check the certificate have a token of their own.

**Digest** (RFC 7616) is written in Blood, not left to libcurl. So every platform has the same algorithms, SHA-256 is always preferred to MD5, and a test can see
that the password never leaves. The server asks, and Vectra answers once, or twice if the server says that its question was too old. After a redirect to
another site it doesn't answer. The body is sent again with the answer, and also the first time.

**Agents and models** can use the login of a saved request. They can't send their own, change it with variables, or see the token: `{{token}}` is shown instead,
also when the API repeats it, or repeats one that went out with a request that failed. The last 50 tokens that were replaced or forgotten stay hidden too. With `--allow-host`, the token server has to be in the list too.

**GraphQL, gRPC, WebSocket** and the runner use the same tokens. WebSocket connections can't use digest.

### In a file

```toml
[auth]
type = "oauth2"
grant = "client-credentials"
token_url = "https://login.example.com/token"
client_id = "shop"
client_secret = "{{secret}}"
scope = "read"
```

The other grants are `password` and `authorization-code`. `client_secret_in = "body"` sends the client in the body instead of a header. An older Vectra
says that it can't load such a file, and leaves it as it is.

## Checked

On Linux, with automatic tests:

- The examples of RFC 7636 and RFC 7616, and wrong answers of every kind.
- Against the Go test server, which shares no code with Vectra: each grant, a refresh token that works once, wrong secrets, the login past visitors with a wrong
  `state` and idle connections, redirects to another site, Cancel within 200 ms, WebSocket and gRPC.
- Digest with MD5 and SHA-256 over HTTP/1.1 and HTTP/2. The server's record of a login has no Basic and no password.
- `vectra-cli` with `send`, `send-saved`, `run`, `to-curl` and `mcp`. No output for an agent had the token or the secret.
- Pictures of the form in both themes and in a narrow window.

**Not checked:** the steps above by a person (a script did them in the installed program), opening a real browser (the program that opens it was run with a stand-in, and got the address as one argument), a real provider such as Google, Microsoft, Auth0 or Keycloak, a screen reader, macOS and Windows.

## Known problems

- Not there: the implicit grant, the device grant, a signed JWT as the client's secret, OpenID Connect's ID tokens, and a token in the URL. OAuth 1.0 is one of the [logins that sign](signing.md). A token server can get a [client certificate](client-certificates.md).
- Some providers don't give a refresh token without an extra parameter, such as `access_type=offline`. Add it to the query of the auth URL.
- A server that only allows a redirect URI on the web, or with `https`, can't be used.
- Digest: only `qop=auth` and servers without `qop`. There is no `auth-int` and no SHA-512-256. Each request is asked again, because the server's question isn't kept.
- A large file is sent twice with digest, the first time for nothing if the server refuses it.
- The passwords of basic auth, bearer tokens and API keys are still saved in the collection's file, as before.
- An OpenAPI import still makes a bearer token out of OAuth 2.0.
- The time that is left is only updated when the window is drawn again.

## Where it lives

| File | What it has |
|---|---|
| `vectra/oauth/token_request.blood` | What is sent to the token server, and reading its answer |
| `vectra/oauth/tokens.blood` | The kept tokens, and who gets the next one |
| `vectra/oauth/signed_in.blood` | The layer that puts a token into each request |
| `vectra/oauth/browser_login.blood` | The login in the browser and the listener |
| `vectra/digest.blood`, `vectra/curl/transport.blood` | Digest, and the second request |
| `vectra/collection_files.blood` | Keeps the secrets out of the files |
| `vectra-app/login/` | The threads and the Authorization tab's part about the token |
| `testserver/oauth.go` | The fake authorization server |
