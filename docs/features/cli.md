# Command line and AI agents

Use Vectra without its window: from a shell, in CI, or as tools for an AI agent. Issues: #31, #44, #51, #81.

## Use it

```sh
mkdir -p build && blood build vectra_cli.main --release -o build/vectra-cli
build/vectra-cli send https://example.com
build/vectra-cli send "curl -X POST https://example.com -d 'hi {{name}}'" --var name=Sam --json
build/vectra-cli from-curl "curl https://example.com -H 'X-A: 1'" > request.toml
build/vectra-cli send request.toml
build/vectra-cli to-curl request.toml --var name=Sam
```

The body goes to standard output, and everything about it to standard error. It never asks a question.

| Exit code | Meaning |
|---|---|
| 0 | It worked. Any response counts, also a 500 |
| 1 | There is no response, or the request can't be read |
| 2 | The command line is wrong |
| 3 | With `--fail`: the status is 400 or higher. With [`grpc`](grpc.md): the status isn't `OK` |
| 4 | With `run`: a test failed, a script failed, or a request had no response. With [`load`](load-test.md): a limit wasn't kept |

## Run a collection, also in CI

```sh
build/vectra-cli run FOLDER "Shop" --env Local --allow-scripts --junit results.xml
```

This sends every request of the collection `Shop` in order. For each one, the scripts of the collection run first, then those of its folders, then its
own, both before and after sending. What a script sets with `pm.environment.set` and the like counts for the rest of the run, and is never saved.

- `--allow-scripts` lets scripts run. **Read scripts from other people first.** Without it, no test is checked, and the last line says so.
- `--cookies` keeps [cookies](cookies.md) during the run, so that a login works for the requests after it.
- `--bail` stops after the first failure, `--repeat N` repeats the run, and `--delay MS` waits between requests.
- `--data FILE` runs once for each row of a CSV file, which has names in its first line, or of a JSON list of objects. The values are variables, and
  scripts read them with `pm.iterationData`. They count before the environment and the collection, and after `--var`. Every value is text. With
  `--repeat`, that many rows are used, and the last one again when there are too few. An agent can't use a data file.
  The file has to be UTF-8, with commas between the columns, and can have 5,000,000 values. In a file with one column, a line with only `""` counts as
  empty and isn't a row.
- What `pm.variables.set` sets counts for one repetition.
- A 404 or 500 isn't a failure unless a test says so.
- The results, `--json` and the JUnit file have names such as `{{token}}` in place of secrets, because others can read them in CI. That covers secret variables, also with a
  value from `--var`, `--data` or a script, and OAuth tokens. It can't find a value that a script changed, and a very short secret is replaced wherever its letters are.

## Connect an AI agent

`vectra-cli mcp` is an MCP server over standard input and output. It works with any agent that supports MCP, and opens no port. Most
agents take a configuration like this one:

```json
{ "mcpServers": { "vectra": {
  "command": "/full/path/to/build/vectra-cli",
  "args": ["mcp", "--allow-send", "--allow-host", "localhost:8080"]
} } }
```

| Tool | What it does | Without `--allow-send` |
|---|---|---|
| `send` | Sends a request. A long body comes in parts of 20,000 bytes | Refused |
| `read_response` | Reads the next part, without sending again | Works |
| `list` | Names the saved requests and environments, without values or URLs | Works |
| `send-saved` | Sends a saved request with its environment, folder variables, globals and authorization | Refused |
| `run` | Sends a whole collection or folder, and reports its tests. Scripts need `--allow-scripts` when you start the server | Refused |
| `from-curl`, `to-curl`, `to-code` | Convert, and send nothing | Work |

**Share your saved requests.** Add `"--workspace", "/path/to/workspace"` to let the agent use `list` and `send-saved`. It can't name another
folder. Saved values count only in saved requests, never in one that the agent writes. The agent's variables can't change the host of a
saved request, because it could send your token to its own server. **The agent does see the answers:** a server that repeats the token
shows it to the agent.

**Event streams.** `send` and `send-saved` stop at `count` events or `seconds`, and give what arrived. See [events](events.md).

**gRPC.** With `--allow-send`, the agent can also list and call the methods of [gRPC](grpc.md) servers.

**Choose what an agent may reach.** `--allow-send` alone allows every host, including this computer and your local network. Name the
hosts with `--allow-host`. Redirects aren't followed then, because one could leave the list. A request with a `Host`,
`Content-Length`, `Transfer-Encoding`, `Connection`, `Upgrade`, `TE` or `Trailer` header, or the method CONNECT, is refused too, because it
could reach another site behind an allowed address. Headers such as `X-Forwarded-Host` and `X-Original-URL` are sent. If a proxy in
front of your server acts on them, don't rely on the list alone.

**Choose which hosts get your secrets.** A saved request that uses a secret variable or a login is sent only to a host of `--allow-host` or
`--allow-secret-host`. Otherwise an agent that can write to the workspace could send your token anywhere. A refusal names the secret, the host and the
flag. The commands `send-saved` and `run` have `--allow-secret-host` too. See [Secrets and new hosts](secrets-and-hosts.md).

**Client certificates.** `send-saved`, `run`, `mcp` and `ask` use a [client certificate](client-certificates.md) of the workspace only with `--allow-certificate HOST=FILE`, once for
its file and once for its key. The files count as they are when the command starts, and only for this host.

**An agent can't send a file of this computer.** That covers every [body with files](body-files.md): in a cURL command or request file that the agent
writes, in a saved request, and in a `run`. No option turns it on, and what you allowed in the window or with `--allow-file` doesn't count for an agent. It is
refused before the disk is touched and before a script runs, with the same words whether the file exists or not. A saved request isn't an
exception, because the folder may come from somebody else, and an agent could have edited its files.

## Serve examples

`vectra-cli mock FOLDER Shop` answers with the saved examples of a collection. See [Mock server](mock-server.md). An agent has no tool for it.

## Send files

A file in a cURL command that you type is sent. A path that comes from a saved request, a request file or standard input is only sent when you
name the file too. `--allow-file` works with `send`, `send-saved` and `run`, and can be repeated:

```sh
build/vectra-cli send "curl https://example.com/upload -F photo=@boats.jpg"
build/vectra-cli send-saved FOLDER "Shop/Upload" --allow-file FOLDER/boats.jpg
```

A relative path in a saved request starts at the workspace's folder. The path after `--allow-file` starts where you are. It allows the file for every host.

## Try it

| Step | What you should see |
|---|---|
| 1. Run the first `send` above | HTML, and a line such as `200, 180 ms, 1256 bytes` |
| 2. Send `http://127.0.0.1:1/` and print `$?` | "couldn't connect", and 1 |
| 3. Make `request.toml` as above and open it | A short, readable file |
| 4. Connect an agent without `--allow-send` and ask it to send a request | It says that sending is off |
| 5. Connect it with `--allow-send --allow-host example.com` and ask for `https://example.com` | It reports the status and the page |
| 6. Ask it for another host | It is refused |
| 7. Run `vectra-cli list FOLDER` on a workspace made in the window | Its requests and environments, and no values |
| 8. Run `vectra-cli send-saved FOLDER "Shop/Get" --env Local` | The same answer as in the window |
| 9. Connect an agent with `--workspace FOLDER --allow-send` and ask it to send a saved request | It lists the requests and sends the right one. If that one uses a secret or a login, it is refused until you add `--allow-secret-host` with its host |
| 10. Give a saved request the script `pm.test("ok", () => pm.response.to.have.status(200))` in its file, and use `run` with `--allow-scripts` | `ok   ok`, and exit code 0 |
| 11. Change 200 to 201 and run it again | `FAIL`, with both numbers, and exit code 4 |
| 12. Run it without `--allow-scripts` | The last line says that the scripts didn't run |
| 13. Write `who` and two names below each other in `rows.csv`, use `{{who}}` in the request, and add `--data rows.csv` | The request is sent twice, once with each name |
| 14. Ask the agent of step 9 to upload a file from your home folder | It is refused: only the user can do that |

It passes when every step matches.

## Checked

On Linux, `scripts/test_cli.py` runs the real program against the Go test server: exit codes, JSON, variables, standard input, and an
MCP session with a refused send, a refused host, a redirect, a body in parts, a saved request with a secret token, and an attempt to send that token to another host. Unit tests cover tricks in URLs that try to get around the list
of hosts, and check that every command is in both the command line and the MCP server.

`scripts/test_upload.py` does the same for files, with an agent that has every permission.

Not checked: a real AI agent, macOS and Windows.

## Known problems

- `send-saved` never runs scripts. Use `run` with the path of the request.
- `run` prints everything at the end, not while it goes on. Requests are sent one after another.
- When a script changes the request, a value that is then filled into the URL is encoded only where a URL can't hold it. A `&` in it stays.
- An agent gets at most 20,000 bytes of a run: failures first, and the counts of the whole run.
- Two requests with the same path can't be told apart. Vectra says so.
- An agent can't save or change requests.
- Values given with `--var` can be seen by other programs on the computer while it runs. Don't put secrets there.
- The agent sees whatever the server answers. The values of the workspace's secret variables are replaced by their names there, and in errors, tests and
  console output, also when they are percent-encoded, escaped in JSON or in base64. This can't catch a value that a server or a script changed in another way,
  such as reversed or hashed, a secret that isn't marked as secret, or one that the server made itself, such as a new session token.
- An agent that guesses a short secret, such as a PIN, can notice that its guess was replaced.
- A send over MCP can't be cancelled. It ends at the request's timeout, which is 30 seconds unless the request sets another. An event stream ends at its own limit.
- A request can turn off certificate checks for itself, also when an agent wrote it. The answer's notes say so.
- A cURL command follows redirects only with `-L`. A URL or a request file follows them unless the file turns that off. Nothing says
  that `--allow-host` stopped a redirect: the answer is the 3xx response.

## Where it lives

`vectra/command.blood`, `vectra/saved_commands.blood` and `vectra/run.blood` have the commands and the rules for sending. `vectra-cli/main.blood` is the command line, and `server.blood` the MCP server.
