# Scripts

Runs a Postman-style script with the common `pm.*` API, and returns its tests, output and changes. Issue: #49.

The command line runs them with [`run`](cli.md). **The window doesn't run scripts yet.**

## Try it

1. Run `blood test vectra.script`. All 11 tests pass.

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
**Not checked:** macOS, Windows, real scripts from exported Postman collections, and an outside security review.

## Known problems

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
