# Postman import

Reads collections and environments that Postman exported as v2.1, and lists whatever it leaves out by name and place. Nothing is
sent or run, and imported scripts aren't trusted. Issue: #16.

## Try it

There is nothing to see yet. Run `blood test vectra/postman_import_tests.blood`: every test passes.

## Checked

- Automated tests, with small samples written by hand from Postman's schema: folders, params, path variables, headers, bodies,
  auth, variables, scripts, settings, every kind of note, wrong versions, size and depth limits, and 2,000 random JSON files.
- Not tested: a collection exported from Postman itself, and the memory used by one near the size limit.

## Known problems

- Only basic, bearer and API key auth are imported. Another kind becomes No Auth and is listed, so that the request never sends the
  folder's credentials instead.
- Saved examples, disabled bodies, disabled scripts, proxies, certificates and settings of a folder are listed, not imported.
- Variables of a single request, and settings other than redirects, TLS verification, cookies and HTTP version, are listed too.
- When a JSON object has one key twice, the last one counts and the first isn't listed.
- The type of a description and of a variable isn't kept. Only `secret` is.
- A Postman field with several files becomes one row for each file.
- v1 and v2.0 collections are refused. Postman can export them as v2.1.
- Limits: 64 MiB, folders 50 deep, and 10,000 notes, after which the rest are only counted.

## Where it lives

`vectra/postman_import.blood`
