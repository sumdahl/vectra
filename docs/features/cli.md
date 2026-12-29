# Command line and AI agents

Use Vectra without its window: from a shell, in CI, or as tools for an AI agent. Issue: #31.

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
| 3 | With `--fail`: the status is 400 or higher |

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
| `send-saved` | Sends a saved request with its environment, folder variables and authorization | Refused |
| `from-curl`, `to-curl` | Convert, and send nothing | Work |

**Share your saved requests.** Add `"--workspace", "/path/to/workspace"` to let the agent use `list` and `send-saved`. It can't name another
folder. Saved values count only in saved requests, never in one that the agent writes. The agent's variables can't change the host of a
saved request, because it could send your token to its own server. **The agent does see the answers:** a server that repeats the token
shows it to the agent.

**Choose what an agent may reach.** `--allow-send` alone allows every host, including this computer and your local network. Name the
hosts with `--allow-host`. Redirects aren't followed then, because one could leave the list. A request with a `Host`,
`Content-Length`, `Transfer-Encoding`, `Connection`, `Upgrade`, `TE` or `Trailer` header, or the method CONNECT, is refused too, because it
could reach another site behind an allowed address. Headers such as `X-Forwarded-Host` and `X-Original-URL` are sent. If a proxy in
front of your server acts on them, don't rely on the list alone.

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
| 9. Connect an agent with `--workspace FOLDER --allow-send` and ask it to send a saved request | It lists the requests and sends the right one |

It passes when every step matches.

## Checked

On Linux, `scripts/test_cli.py` runs the real program against the Go test server: exit codes, JSON, variables, standard input, and an
MCP session with a refused send, a refused host, a redirect, a body in parts, a saved request with a secret token, and an attempt to send that token to another host. Unit tests cover tricks in URLs that try to get around the list
of hosts, and check that every command is in both the command line and the MCP server.

Not checked: a real AI agent, macOS and Windows.

## Known problems

- `send-saved` sends one request at a time. Running a whole folder comes later.
- Two requests with the same path can't be told apart. Vectra says so.
- An agent can't save or change requests.
- Values given with `--var` can be seen by other programs on the computer while it runs. Don't put secrets there.
- The agent sees whatever the server answers, including secrets in it.
- A send over MCP can't be cancelled. It ends at the request's timeout, which is 30 seconds unless the request sets another.
- A request can turn off certificate checks for itself, also when an agent wrote it. The answer's notes say so.
- A cURL command follows redirects only with `-L`. A URL or a request file follows them unless the file turns that off. Nothing says
  that `--allow-host` stopped a redirect: the answer is the 3xx response.

## Where it lives

`vectra/command.blood` and `vectra/saved_commands.blood` have the commands and the rules for sending. `vectra-cli/main.blood` is the command line, and `server.blood` the MCP server.
