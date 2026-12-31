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
| 7. Press **Folder** and open a folder that has only files that Postman exported | The sidebar names them, each with **Import**. Press it: the collection appears, and the file stays as it was (Issue: #151) |

Globals join those of the workspace. One that is there with another value stays, and is listed.

It passes when every step matches. Step 5 matters most: nobody has tried it with a real collection yet.

`import` takes several files. A bad one doesn't stop the others, and the exit code is then 1. `--json` prints the result for each file.

## Variables that look like secrets

Collections and environments often have a `token` or `password` that isn't marked as secret in Postman. Its value then goes into a file that Git sees. So the import names each
variable (Issue: #129)

- whose name says so, such as `token`, `api_key` or `password`, unless the value is `true`, `false`, an address or the name of another variable
- whose value is a signed token (JWT), or an address with a login or a token in it.

**Nothing is made secret by itself.** In the window, the list has a button such as "Make 2 variables secret". It takes the values out of the files that Git sees and puts them in
the private file in `.vectra`. When Git already had one, the old value stays in its history, so make a new password or token then.

In saved [examples](examples.md), the value of such a variable becomes `{{its name}}` at once, like other secrets that Vectra knows.

| Step | What you should see |
|---|---|
| 1. In Postman, give a collection a variable `token` of the default type, with a value. Export it, and import it in Vectra's window | "the variable token looks like a secret, and was kept", and a button **Make 1 variable secret** |
| 2. Press **OK** instead, and look in `collection.toml` | The value is there |
| 3. Delete the collection, import it again, and press the button | `token` has `secret = true` in the file, `grep -r` finds the value only in `.vectra`, and requests with `{{token}}` still work |

## Checked

- Automated tests, with small samples written by hand from Postman's schema: folders, params, path variables, headers, bodies,
  auth, variables, scripts, settings, every kind of note, wrong versions, size and depth limits, and 2,000 random JSON files.
- `scripts/test_import.py` uses the real program: good and bad files together, a second import, where a secret value is kept, and running what was imported.
- Not tested: a collection exported from Postman itself, and the memory used by one near the size limit.

## Known problems

- When a folder is opened, only the first 100 JSON files right in it are looked at, and 5 are offered. OpenAPI files and folders inside aren't. Use **Import** for those.
- What looks like a secret and was typed in full, such as a password in a body, a token in a header or a login, is imported, because the request needs it. It is named, with its place and without its value.
  Make it a secret variable before you share the collection.
- Many such values have harmless names, such as `x` with a random text. Those are not named.
- A value that is in a request too, not only in its variable, stays in that request when the variable becomes secret. The import names the request.
- `vectra-cli import` only names variables. To make one secret, open the workspace in the window, or export again from Postman with the type "secret".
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
