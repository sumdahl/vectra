# Saved requests

The request that a person edits and saves, and the step that fills its variables, joins its params into the URL, and adds its
body and auth. Issue: #16.

## Try it

There is nothing to see yet. Run `blood test vectra/prepare_request_tests.blood`: every test passes.

## Checked

- Automated tests: rows switched off, repeated names, encoding once, path variables, each kind of body, each kind of auth,
  inherited auth, headers that win over generated ones, and requests shown without their secrets.
- Not tested: how servers read the result. That needs a send through `Transport.Curl`.

## Known problems

- `Request` has no redirect, TLS, HTTP version or cookie settings yet. They are saved, and reported when they are set.
- Files in a body aren't read, because this package has no disk access. They are reported, and the body lacks them.
- A param without `=`, such as `?flag`, is sent as `?flag=` when it is in the table. In the URL itself it stays as written.
- `+` in a param is sent as it is, so a server may read it as a space. Write `%2B` for a plus sign.
- Basic auth encodes the names of secrets too when a request is filled with `secrets: .KeepName`, so they aren't readable.

## Where it lives

`vectra/saved_request.blood` has the types, and `vectra/prepare_request.blood` the step to a `Request`.
