# Cookies

Cookies that a server sets are sent with the next request to the same site. So far only a collection run on the command line keeps them, and only when you ask. Issue: #71.
The window comes with #56.

## Try it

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

## Checked

Unit tests: about 90 cases for where a cookie goes, public suffixes, URLs written to confuse, the prefixes, dates and limits. Network tests: a login that redirects, another host, and
turning it off. `scripts/test_run.py` does it with the real program. Not checked: a real site, macOS and Windows.

## Known problems

- Cookies are forgotten when the run ends. There is no way to see them.
- A URL with a user name, or a host outside ASCII such as `shöp.com`, gets no cookies. Write such a host as `xn--...`.
- A Secure cookie isn't sent to `http://localhost`. Some browsers do that.
- SameSite is ignored, and WebSocket connections and scripts (`pm.cookies`) don't use cookies.
- The list of public suffixes only changes with a new version of Vectra.

## Where it lives

`vectra/cookie_jar.blood` has the rules, `vectra/cookies.blood` keeps the jar, and `vectra/curl/transport.blood` uses it.
