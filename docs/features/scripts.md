# Scripts

Runs Postman-style scripts with the common `pm.*` API before and after a request, in the window and with [`run`](cli.md) on the command line.
Issues: #49, #64, #66, #83, #133.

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
| 13. Write ``Array(4294967295).join('x')`` before the request, and send | After 5 seconds: the script was stopped |
| 14. Send it again, and `pkill -9` Vectra before it ends | `pgrep -f vectra-script-process` finds nothing. On Windows, end Vectra in the Task Manager: no second Vectra stays in its list |
| 15. Press **…** beside a collection or folder, then **Settings** and **Scripts**. Write `console.log("from the folder")` | A dot beside Scripts and Pre-request. **Save** can be pressed |
| 16. Press **Close** | It asks first. **Cancel** keeps what you wrote |
| 17. Press **Save**, then **Close**, and send a request of that folder | **Test Results** has `from the folder` before the output of the request's own script |

## Trust in the window

- Trust is for a whole collection. It is kept in `trusted-scripts.json` in Vectra's settings folder (`~/.config/vectra` on Linux), with a hash of all
  scripts in the collection and where they are. When it can't be read, nothing is trusted.
- A script that you edit in Vectra stays trusted, also one of a collection or folder. In a collection that isn't trusted, writing one doesn't allow the others. A change by another program ends the trust when Vectra opens the workspace the next time.
  Until then, Vectra runs the scripts that it loaded.
- Moving a request with scripts out of a collection that isn't trusted ends the trust of the collection that it comes into.
- A copy of the folder isn't trusted. A list inside the open workspace isn't used.
- Scripts that you write in a new tab run without a question. After its request was deleted, or another workspace was opened, a tab asks again.
- **Send without scripts** counts for the collection until Vectra closes.

## Scripts of a collection or folder

They are beside its variables, in the same editor as those of a request. They run for every request inside, from the collection inwards. A change
counts when it is saved. An unsaved one [comes back after a crash](keep-work.md), and isn't trusted until you review it.

## Variables in the window

What a script sets with `pm.environment`, `pm.collectionVariables` or `pm.globals` is used by the next sends, also after a
restart. It counts instead of the saved value, which stays as it is. The old names, such as `postman.setEnvironmentVariable`, work too.

It is kept in `.vectra/script-values.toml` in the workspace. Git ignores that folder, and only you can read the file. It isn't encrypted. It is never in
a shared file, an export or the history. The screen of the environment, the globals or the collection lists the names under **Set by scripts**.
**Use the saved values** there drops them. Saving that screen, or the variables of a folder in the collection, does the same.

Known problems:

- When two windows have the same workspace open, the one whose script ran last decides what is kept.
- What scripts set in the collection runner, the CLI or a load test isn't kept after the run.

`pm.variables` counts for one send.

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
- The system also limits its processor time. What else it takes away differs, see below.
- What it writes is only used when it is exactly the expected JSON. Anything else is a script error, and so is a crash.

What the system takes away from the process. A script has no function for any of this, so it only counts when a script finds an error in
the engine and takes over its process:

| | Linux and macOS | Windows |
|---|---|---|
| Start another process | No | No |
| Write to the user's files | No | No. It runs at the lowest integrity level, "untrusted" |
| **Read files** | No, it can't open any | **Yes, what the user can read** |
| **Use the network** | No, it can't open a connection | **Yes** |
| Memory | The engine's own limit | Also a limit from the system, 144 MB above the engine's and the input |
| Ends with Vectra | Linux does it. On macOS the process sees it by itself | Windows does it, with a job object |

Windows can only take away files and network when it starts a process in an app container, which Blood's process package can't do.

## Limits

- 5 seconds and 256 MB for each script. The first 1,000 lines of output and 10,000 characters of each line are kept, and at most 64 MB of results
- A response and a request that are larger than 200 MB as JSON aren't given to a script, and the script fails with that reason. JSON can write one byte as six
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

On Windows, in CI on Windows Server 2025:

- All tests of the engine, also the 12 stuck scripts, with the same 200 ms for the time limit and Cancel, and the 40 memory limits.
- `scripts/test_script_process.py` reads the process from outside: its arguments, its empty environment, its working folder (the system's), its
  integrity level, and each open file. Those are its two pipes, the closed error stream, its working folder, and at most a device of Windows for
  random numbers. A file that Vectra has open and could pass on isn't among them.
- A process that ends like after a crash gives a script error, and the next request still runs. No process is left after Vectra is killed or gets
  Ctrl+Break. Windows has no other signals, and Ctrl+C can't be sent to one group of processes, so those two stand for the three on Linux.
- Not checked there: the limits on memory, processor time and other processes one by one. No script runs when Windows refuses to set them.

The new process costs about 4 ms for each script with the command line. A script process takes 6 to 7 ms in all there, and 12 to 13 ms with
the window's program, which loads more libraries.
- In the window, tests cover the order of the scripts, the question, sending without scripts, trust after an edit here, after a change on disk, after a copy
  and with a damaged list, variables that stay out of every file, and an endless script that is cancelled while the user types. One test uses a real server.

**Not checked:** the steps above by a person (a script did them in the installed program), macOS and Windows by hand, what the process costs on Windows, real scripts from exported Postman collections, and an outside security review.

## Known problems

- When a script is stopped inside a built-in function, its earlier tests and changes are lost. The error says so. A script that is stopped
  anywhere else keeps them.
- Scripts don't run on Linux without glibc. They fail with a message.
- On Windows a script that takes over its process could read the user's files and use the network, see the table above.
- On Windows, if Vectra is killed in the moment between creating a script's process and putting it in its job, an empty process stays. It never
  started, so it has no script and no data, and runs nothing.
- The dialog shows the first 20,000 bytes of code. When that isn't all, its first line says so. The script of the request that you send comes first, then those of the folders around it.
- Fetching a GraphQL schema and opening a WebSocket connection run no scripts.
- The variables screen shows the saved values, not those that a script set.
- A cancelled send loses its output and what its scripts set, also when the response had already come.
- The results are plain text without colours. 256 KB of them are kept, and 4,000 bytes of each name, message and line.
- Two Vectra windows that change their trust at the same moment can lose one of the changes. Then it asks again.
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
- `vectra/script/shim.c`: what the script's process does. `process_posix.h` and `process_windows.h`: its limits on each system
- `vectra/script/engine.blood`: starts the process and checks its results
- `vectra/run.blood`: `ScriptedRequest.send`, the order that the window and the command line share
- `vectra-app/scripts/`: `trust.blood`, `changes.blood` (variables), `report.blood` (Test Results) and `view.blood` (the editors)
