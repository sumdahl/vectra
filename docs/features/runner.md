# Collection runner

Runs every request of a collection or folder in the window, one after another, and shows the results while they come in. Issue: #87.
`vectra-cli run` does the same without a window, see [Command line](cli.md).
**Performance** at the top of the runner is a [load test](load-test.md).

## Try it

Open a workspace with a few requests. At least one has the script `pm.test("ok", () => pm.response.to.have.status(200))`.

| Step | What you should see |
|---|---|
| 1. Press **...** beside a collection, then **Run** | The runner, in place of the tabs |
| 2. Press **Run** | A question about the scripts, with their code |
| 3. Press **Trust and run** | A line for each request, with PASS or FAIL, tests, status and time |
| 4. Pick a line, also with the arrow keys | Its tests and console output on the right |
| 5. Set **Iterations** to 200 and **Delay** to 50 ms, so that a server on this computer isn't done at once, and run again. Click a request in the sidebar | The request opens, and **Running** at the left shows that the run goes on |
| 6. Press **Running**, then **Cancel** | The run ends at once, and what is done stays |
| 7. Write `who` and two names below each other in a file, use `{{who}}` in a request, type the file's path in **Data file**, empty **Iterations**, and run | One iteration for each name |
| 8. Make one request fail, tick **Stop after the first failure**, and run | The run stops there. **Only failures** shows just that line |

It passes when every step matches.

## How it works

- It uses the saved requests, the picked environment, and what scripts set since the start of Vectra. What scripts set during a run ends with it.
- One run goes on at a time, on its own thread. Closing the window ends it.
- Scripts run only when you trust the collection. A request with a file is sent only if you allowed that file for that host: send it once by itself first.
- When a request doesn't check the server's certificate, the run says so above the results, and in the details of that result. In a wide window its line also says "TLS not verified". Before a load test, the question says it beside the address.
- **Cancel** also ends a run that still reads its data file. After a very large file, the next run can need a moment before it starts.
- Response bodies aren't kept. The list has at most 10,000 lines and 32 MB of text, and the totals count everything.

## Checked

- Automated tests: the questions, options that are wrong, data files, cancel while waiting, sending and reading a large file, a request with a file, and the limits.
- A network test sends 1,000 requests to the Go test server, and cancels a request that waits.
- Pictures in both themes, also in a small window.
- **Not checked:** the steps above by a person (a script did them in the installed program), a screen reader, macOS and Windows by hand, and drawing times during a run.

## Known problems

- A request that would take a secret to a [new host](secrets-and-hosts.md) isn't sent. Send it once by itself to allow that.
- Changes in a tab that aren't saved don't count.
- A data file with millions of rows needs much more memory than its size: about 2.6 GB for 4.9 million rows with `vectra-cli run`.
- Requests can't be left out or put in another order, and a run isn't kept after Vectra closes. For a report file, use `vectra-cli run --junit`.
- `DESIGN.md` also asks for a preview of the data file, for what each request sent and received, and for an export. They aren't there yet.
- The list doesn't follow the newest line. The totals above it do.
- A status such as 404 doesn't fail a request. Only a test, a script error or a missing answer does.

## Where it lives

`vectra/run.blood` is the engine. `vectra-app/runner/run_worker.blood` runs it on a thread, and `run_screen.blood` is the screen.
