# Postman import

Reads collections, environments and globals that Postman exported as v2.1, and lists whatever it leaves out by name and place. Nothing is
sent or run, and imported scripts aren't trusted. Issues: #16, #65 for the command line, and #59 for globals.

## Try it

In Postman, export a collection as **Collection v2.1**, and an environment. Then:

| Step | What you should see |
|---|---|
| 1. `mkdir work`, then `vectra-cli import work shop.json local.json` | "Imported the collection ..." and "Imported the environment ...", and a line for everything that was left out |
| 2. `vectra-cli list work` | The same folders and requests as in Postman, in the same order |
| 3. Do step 1 again | "the workspace already has ...", and nothing changes |
| 4. `vectra-cli run work "Shop" --env Local` | The same status for each request as in Postman. Scripts don't run |
| 5. Read the scripts, then add `--allow-scripts` | The same tests pass as in Postman's own runner |
| 6. In the window, open the folder `work` | The same collection. "Import" in the sidebar does the same as step 1 |

Globals join those of the workspace. One that is there with another value stays, and is listed.

It passes when every step matches. Step 5 matters most: nobody has tried it with a real collection yet.

`import` takes several files. A bad one doesn't stop the others, and the exit code is then 1. `--json` prints the result for each file.

## Checked

- Automated tests, with small samples written by hand from Postman's schema: folders, params, path variables, headers, bodies,
  auth, variables, scripts, settings, every kind of note, wrong versions, size and depth limits, and 2,000 random JSON files.
- `scripts/test_import.py` uses the real program: good and bad files together, a second import, where a secret value is kept, and running what was imported.
- Not tested: a collection exported from Postman itself, and the memory used by one near the size limit.

## Known problems

- What looks like a secret and was typed in full, such as a password in a body, a token in a header or a login, is imported, because the request needs it. It is named, with its place and without its value.
  Make it a secret variable before you share the collection. Variables with such names that Postman doesn't call secret are not named.
- Basic, bearer, API key, digest, [OAuth 2.0](oauth.md), and [AWS, JWT and OAuth 1.0](signing.md) auth are imported. Tokens, the implicit grant and a redirect URI that isn't on this computer are left out and listed. Another kind becomes No Auth and is listed, so that the request never sends the
  folder's credentials instead.
- [Client certificates](client-certificates.md) are imported for each host, with their password. Patterns such as `https://*.example.com/*` are listed.
- Saved examples become [examples](examples.md), without the secrets that Vectra can find. Up to 100 for each request, with bodies of up to 1 MB. The rest is listed.
- Disabled bodies, disabled scripts, proxies and settings of a folder are listed, not imported.
- Variables of a single request, and settings other than redirects, TLS verification, cookies and HTTP version, are listed too.
- When a JSON object has one key twice, the last one counts and the first isn't listed.
- The type of a description and of a variable isn't kept. Only `secret` is.
- A Postman field with several files becomes one row for each file.
- v1 and v2.0 collections are refused. Postman can export them as v2.1.
- Limits: 64 MiB, folders 50 deep, and 10,000 notes, after which the rest are only counted.

## Where it lives

`vectra/postman_import.blood` reads the files, after `vectra/import_file.blood` found out what they are. `vectra-cli/import.blood` and `vectra-app/library/keeper.blood` save them
