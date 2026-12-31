# Saved requests

The request that a person edits and saves, and the step that fills its variables, joins its params into the URL, and adds its
body and auth. Issue: #16.

## Try it

There is nothing to see yet. Run `blood test vectra/prepare_request_tests.blood`: every test passes.

`//` and `/* */` comments in a raw JSON body are only notes, as in Postman: they are saved, but not sent (Issue: #140). The body stays as typed without a comment, with
one that never ends, with a string that isn't closed on its line, with another format, or with a `Content-Type` that isn't plain JSON, such as `application/jsonc`.

## Checked

- Automated tests: rows switched off, repeated names, encoding once, path variables, each kind of body, each kind of auth,
  inherited auth, headers that win over generated ones, and requests shown without their secrets.
- Not tested: how servers read the result. That needs a send through `Transport.Curl`.

## Known problems

- A password in a comment is saved with the body, and exported to a Postman file. The list of what looks like a secret doesn't name it. Delete old passwords instead.
- `Request` has no HTTP version setting yet. It is saved, and reported when it is set.
- Files in a body are read by whoever sends it, because this package has no disk access. See [Files in a body](body-files.md).
- A param without `=`, such as `?flag`, is sent as `?flag=` when it is in the table. In the URL itself it stays as written.
- `+` in a param is sent as it is, so a server may read it as a space. Write `%2B` for a plus sign.
- Basic auth encodes the names of secrets too when a request is filled with `secrets: .KeepName`, so they aren't readable.

## Where it lives

`vectra/saved_request.blood` has the types, and `vectra/prepare_request.blood` the step to a `Request`.
