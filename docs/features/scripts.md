# Scripts

Runs Postman-style scripts with the common `pm.*` API before and after a request, in the window and with [`run`](cli.md) on the command line.
Issues: #49, #64.

## Try it

Start the [test server](../../testserver/README.md) and Vectra. `SERVER` below is the server's `http` address.

| Step | You should see |
|---|---|
| 1. In a new tab, type `SERVER/anything?id={{id}}`. Open **Scripts** and write `pm.globals.set("id", "7"); console.log("set")` | A dot beside Scripts and Pre-request |
| 2. Pick **Post-response**, and write `pm.test("ok", () => pm.response.to.have.status(200)); pm.test("no", () => pm.response.to.have.status(500))` | |
| 3. Send | The answer has `id=7`. A badge says **1 test failed** |
| 4. Open **Test Results (1/2)** | The failed test with its reason, then the passed one, the console output, and the names of the variables that were set |
| 5. Save the request in a collection, and send it | A dialog shows the scripts and says what they can do. Enter doesn't allow them |
| 6. Press **Send without scripts** | With `id` still set, the answer comes. The badge says that the scripts didn't run |
| 7. In **Scripts**, press **Review scripts**, then **Trust**. Send | Scripts run without a question |
| 8. Close Vectra, start it, and send the request again | No question, because nothing changed |
| 9. Close Vectra. Change the script in the request's file with another editor. Start Vectra and send | It asks again |
| 10. Write `while (true) {}` before the request, send, type somewhere, and press **Cancel** | Typing works. The send stops at once |
| 11. Send it again and wait | After 5 seconds: the script took too long. Nothing was sent |
| 12. Write `nope()` before the request, and send | **The request wasn't sent**, with the line and the reason |

## Trust in the window

- Trust is for a whole collection. It is kept in `trusted-scripts.json` in Vectra's settings folder (`~/.config/vectra` on Linux), with a hash of all
  scripts in the collection and where they are. When it can't be read, nothing is trusted.
- A script that you edit in Vectra stays trusted. A change by another program ends the trust when Vectra opens the workspace the next time.
  Until then, Vectra runs the scripts that it loaded.
- Moving a request with scripts out of a collection that isn't trusted ends the trust of the collection that it comes into.
- A copy of the folder isn't trusted. A list inside the open workspace isn't used.
- Scripts that you write in a new tab run without a question. After its request was deleted, or another workspace was opened, a tab asks again.
- **Send without scripts** counts for the collection until Vectra closes.

## Variables in the window

What a script sets with `pm.environment`, `pm.collectionVariables` or `pm.globals` is used by the next sends until Vectra closes or opens a workspace. It is
never written to a file. Saving the environment, or the variables of a folder in the collection, brings the saved values back.
`pm.variables` counts for one send.

## What a script can use

- `pm.test`, `pm.test.skip`, tests that are `async`, and tests that take a `done` callback
- `pm.expect` with chai's usual checks. An unknown check fails the test instead of passing silently
- `pm.response`: `code`, `status`, `responseTime`, `responseSize`, `headers`, `text()`, `json()`, and `to.have.status`, `header`, `body` and `jsonBody`
- `pm.request`: a pre-request script can change the method, URL, headers and body
- `pm.environment`, `pm.collectionVariables`, `pm.globals`, `pm.variables`, `pm.iterationData`, `pm.info`
- `console.log`, `info`, `warn` and `error`, and `await`

## Limits

- 5 seconds and 256 MB for each script. The first 1,000 lines of output and 10,000 characters of each line are kept
- No files, network, processes or modules. Every script gets a new engine, so nothing stays for the next one
- A script that isn't trusted doesn't run

## Checked

On Linux: endless loops, a slow regular expression, endless promises, deep recursion, too much memory and output, cancelling one of two running scripts,
and secrets that must stay hidden. The C code was also tried with Clang's address and undefined behaviour checks.
In the window, tests cover the order of the scripts, the question, sending without scripts, trust after an edit here, after a change on disk, after a copy
and with a damaged list, variables that stay out of every file, and an endless script that is cancelled while the user types. One test uses a real server.
**Not checked:** the steps above by hand, macOS, Windows, real scripts from exported Postman collections, and an outside security review.

## Known problems

- In the window, a script of a collection or folder can only be read, in the dialog, and not edited. Edit its `folder.toml` or `collection.toml`.
- The dialog shows the first 20,000 bytes of code, and says how many scripts are missing.
- Fetching a GraphQL schema and opening a WebSocket connection run no scripts.
- The variables screen shows the saved values, not those that a script set.
- A cancelled send loses its output and what its scripts set, also when the response had already come.
- The results are plain text without colours. 256 KB of them are kept, and 4,000 bytes of each name, message and line.
- Two Vectra windows that change their trust at the same moment can lose one of the changes. Then it asks again.
- `pm.sendRequest`, `pm.cookies`, `pm.visualizer`, `setTimeout`, `require` and the old `postman.*` functions don't work. Those that exist say so.
- `pm.request.url` is text with `getHost()` and `getPath()`, not Postman's URL object.
- A script sees a body that isn't text with replacement characters.
- A script that damages `Object.prototype.toJSON` loses its results, and gets an error.
- When two promises fail and the script handles the first one late, the second failure isn't reported.
- Stopping a script can take 20 ms, and writing down its results up to half a second more.

## Where it lives

- `vectra/script_engine.blood`: the contract
- `vectra/script/api.js`: everything a script sees
- `vectra/script/shim.c`: the limits. `engine.blood`: the Blood side
- `vectra/run.blood`: `ScriptedRequest.send`, the order that the window and the command line share
- `vectra-app/scripts/`: `trust.blood`, `changes.blood` (variables), `report.blood` (Test Results) and `view.blood` (the editors)
