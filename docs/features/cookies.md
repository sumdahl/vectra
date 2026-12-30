# Cookies

Cookies that a server sets are sent with the next request to the same site. The window keeps them. On the command line only a collection run does, and only when you
ask. Issues: #71, #56.

## Try it in the window

Start the [test server](../../testserver/README.md) and Vectra. `HTTP` is the server's `http` address.

| Step | What you should see |
|---|---|
| 1. Send `HTTP/cookies/set?login=yes`, then `HTTP/cookies` | The second answer has `login` with `yes` |
| 2. Press **Cookies** beside Send | `login` below the server's address, with a hidden value |
| 3. Press **Show values**, close the dialog, and open it again | `yes`, and then it is hidden again |
| 4. In **Settings**, turn off **Send and keep cookies**, and send `HTTP/cookies` | No cookies in the answer |
| 5. Turn it on. Add the header `Cookie` with `mine=1`, and send | Only `mine` |
| 6. Remove the header. In **Cookies**, press **Delete** beside `login`, and send | No cookies |
| 7. Send `HTTP/response-headers?Set-Cookie=keep%3D1%3B%20Path%3D%2F%3B%20Max-Age%3D86400`, close Vectra, start it, and open **Cookies** | `keep` is there, until tomorrow |
| 8. Press **Delete all** | "There are no cookies." |
| 9. Close Vectra, write `{` into `~/.config/vectra/cookies.json`, and start it | It says that the saved cookies couldn't be read |

## Try it on the command line

| Step | What you should see |
|---|---|
| 1. Make a collection whose first request logs in and gets a cookie, and whose second needs that cookie | |
| 2. `vectra-cli run FOLDER Collection` | The second request isn't logged in |
| 3. Add `--cookies` | It is |
| 4. Set `cookies = false` under `[settings]` in the second request's file, and run again | It isn't logged in |

It passes when every step matches.

## Rules

- RFC 6265 decides which cookie goes where: domain, path, Secure, expiry, and the prefixes `__Host-` and `__Secure-`.
- A cookie for a whole public suffix, such as `co.uk` or `github.io`, is refused. The list from publicsuffix.org is built in. It is from 2026-12-23, under the Mozilla
  Public License 2.0.
- Each redirect is looked at again, so a cookie never follows one to another site.
- A `Cookie` header that you write yourself is sent instead of the kept cookies.

## Where they are kept

The window keeps cookies that have an end date in `cookies.json` in Vectra's settings folder (`~/.config/vectra` on Linux). Only the user can read it, and it is replaced in one
step. It isn't encrypted. Cookies without an end date are only in memory, until Vectra closes. All workspaces share one jar.

The jar is in memory, and the requests that run at the same time share it. The disk is used on a thread of its own, after a send and after a change in the dialog.

## Checked

Unit tests: about 90 cases for where a cookie goes, public suffixes, URLs written to confuse, the prefixes, dates and limits. Network tests: a login that redirects, another host, and
turning it off. `scripts/test_run.py` does it with the real program. In the window, tests cover the dialog, the file, a new start, a damaged file, a disk that refuses, and a login on the test server with and without scripts.
Not checked: the steps in the window by a person, a real site, a screen reader, macOS and Windows.

## Known problems

- On the command line, cookies are forgotten when the run ends, and can't be listed.
- The window can't add or change a cookie. The dialog lists 200 of them, and cuts long names and values.
- Two Vectra windows each have their own jar. The one that saves last decides what is in the file.
- On Windows, the file has the rights of its folder.
- A URL with a user name, or a host outside ASCII such as `shöp.com`, gets no cookies. Write such a host as `xn--...`.
- A Secure cookie isn't sent to `http://localhost`. Some browsers do that.
- SameSite is ignored, and WebSocket connections and scripts (`pm.cookies`) don't use cookies.
- The list of public suffixes only changes with a new version of Vectra.

## Where it lives

`vectra/cookie_jar.blood` has the rules, `vectra/cookies.blood` keeps the jar, and `vectra/curl/transport.blood` uses it.
`vectra-app/library/cookies.blood` has the file and the dialog.
