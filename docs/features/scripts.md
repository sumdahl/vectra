# Scripts

Runs a Postman-style script with the common `pm.*` API, and returns its tests, output and changes. Issues: #49 and #66.

The command line runs them with [`run`](cli.md). **The window doesn't run scripts yet.**

## Try it

1. Run `blood test vectra.script`. All 18 tests pass.
2. Save a request with the post-response script `Array(4294967295).join('x')`, and run it with `vectra-cli run FOLDER Shop --allow-scripts`.
   It ends after about 5 seconds, says that the script was stopped, and the other requests still run.
3. Run step 2 again, and in another terminal `pkill -9 vectra-cli` before it ends. `pgrep -f vectra-script-process` finds nothing.

## What a script can use

- `pm.test`, `pm.test.skip`, tests that are `async`, and tests that take a `done` callback. The first `done` counts
- `pm.expect` with chai's usual checks. An unknown check fails the test instead of passing silently
- `pm.response`: `code`, `status`, `responseTime`, `responseSize`, `headers`, `text()`, `json()`, and `to.have.status`, `header`, `body` and `jsonBody`
- `pm.request`: a pre-request script can change the method, URL, headers and body
- `pm.environment`, `pm.collectionVariables`, `pm.globals`, `pm.variables`, `pm.iterationData`, `pm.info`
- `console.log`, `info`, `warn` and `error`, and `await`

## Its own process

Some functions built into the engine never look at the clock, and running out of memory can damage the engine. So each script runs in a new
process, which Vectra can always end.

- It is the same program, started again with one hidden argument. `shim.c` sees that before `main` starts. On Linux the system finds the
  program itself, so neither `PATH` nor the working folder can point to another one.
- It gets no environment variables and no arguments with data. It has only its input, its output and a closed error stream. The script and
  the request go through its input.
- It ends when Vectra cancels it, when the script's time is over, and when Vectra itself ends or is killed.
- The system also limits its processor time, and it can't open files, start processes or write to files.
- What it writes is only used when it is exactly the expected JSON. Anything else is a script error, and so is a crash.

## Limits

- 5 seconds and 256 MB for each script. The first 1,000 lines of output and 10,000 characters of each line are kept, and at most 64 MB of results
- No files, network, processes or modules. Nothing stays for the next script
- A script that isn't trusted doesn't run

## Checked

On Linux:

- Endless loops, a slow regular expression, endless promises, deep recursion, too much memory and output, and secrets that must stay hidden.
- 12 scripts that stay inside a built-in function, also while the results are written. Each ends less than 200 ms after its time limit, and
  the 9 that are stuck before that end less than 200 ms after Cancel. Measured: 110 to 114 ms after the limit, and 1 to 2 ms after Cancel.
- A process that is killed in the middle of a run gives a script error, and the next request still runs. No process is left after Vectra is
  killed, stopped or interrupted. `scripts/test_script_process.py` checks this, and what the process gets.
- `eql`, `throw` and `done` were compared with the real Postman sandbox 6.9.0.
- The C code with Clang's address and undefined behaviour checks, at about 500 memory limits. They found one error, in quickjs-ng 0.18.0
  itself: its parser reads outside its memory when that runs out. Only the script's own process can be damaged.

The new process costs about 4 ms for each script with the command line. A script process takes 6 to 7 ms in all there, and 12 to 13 ms with
the window's program, which loads more libraries.

**Not checked:** macOS, real scripts from exported Postman collections, and an outside security review.

## Known problems

- When a script is stopped inside a built-in function, its earlier tests and changes are lost. The error says so. A script that is stopped
  anywhere else keeps them.
- Scripts don't run on Windows yet, and not on Linux without glibc. They fail with a message.
- `pm.sendRequest`, `pm.cookies`, `pm.visualizer`, `setTimeout`, `require` and the old `postman.*` functions don't work. Those that exist say so.
- `pm.request.url` is text with `getHost()` and `getPath()`, not Postman's URL object.
- A script sees a body that isn't text with replacement characters.
- A script that damages `Object.prototype.toJSON` loses its results, and gets an error.
- When `done()` is followed by `done(error)`, Postman lists the test twice, as passed and as failed. Vectra lists it once, as passed.
- When two promises fail and the script handles the first one late, the second failure isn't reported.
- Dates use the system's time zone, not the `TZ` variable, because the process gets no variables.
- A program that only starts with `LD_LIBRARY_PATH` can't run scripts, for the same reason.

## Where it lives

- `vectra/script_engine.blood`: the contract
- `vectra/script/api.js`: everything a script sees
- `vectra/script/shim.c`: what the script's process does, and its limits
- `vectra/script/engine.blood`: starts the process and checks its results
