# Testing MCP servers

Connects to an MCP server over HTTP, lists its tools, prompts and resources, and calls them. Issue: #117.
Starting a server as a program on this computer (stdio) isn't there yet. This page is about testing someone's server. The server that is
built into Vectra is in [Command line and AI agents](cli.md).

## Try it

Start the test server and Vectra as in [Sending](sending.md). `HTTP` is the `http` address it prints.

| Step | What you should see |
|---|---|
| 1. Press Ctrl+T, open the menu of methods beside the URL, and pick MCP | The sections Call, Headers, Authorization and Settings |
| 2. Type `HTTP/vectra/mcp` as the URL, and press Connect | "7 tools, 3 prompts, 4 resources", the list, and every message in both directions. The lists came in pages of two |
| 3. Search for `gre`, and pick `greet` with the arrow keys and Enter | Its name, its description, and an example of its arguments |
| 4. Change the name to yours, and press Ctrl+Enter | "Hello," and your name. Messages has the call and its result as they were sent |
| 5. Change the arguments to `{"name": 7}` and send | "name has to be a text", and nothing is sent. Send anyway sends it, and the server's error is shown |
| 6. Pick `add` | It asks before it replaces what you wrote |
| 7. Send `{"a": 1, "b": 2}` to `add` | The structured result `{"total": 3}` |
| 8. Call `picture` | A text and an image. Picking a row shows that part |
| 9. Call `fail` | "The tool failed", with what it said |
| 10. Call `slow` with `{"name": "x", "count": 0}` | A new progress message many times a second |
| 11. Press Cancel, and open `HTTP/vectra/mcp/running?name=x` in another tab | "Cancelled after ..." at once, and the messages stay. The server says 0 |
| 12. Pick Prompt, then `review`, and send it with a text | A message with the role "User" |
| 13. Pick Resource, then `note:///any/{id}`. Put a number in the place of `{id}` and send | The text of that note |
| 14. Pick a bearer token `{{token}}` in Authorization, with a secret variable `token`, and call `header` | The tool gives the header back. The messages that Vectra sent never show the token |
| 15. Do steps 2, 4 and 11 with `HTTP/vectra/mcp/legacy` | The same, with `initialize` and a session. Cancel sends `notifications/cancelled` |
| 16. Call `ask` at `HTTP/vectra/mcp/asks` | The server's `sampling/createMessage` is in the messages, with Vectra's refusal after it |
| 17. Save the request in a collection, quit Vectra, and open it again | Everything is the same. In the collection's folder there is a readable file |
| 18. Run `vectra-cli send-saved WORK "COLLECTION/REQUEST"` | It says that this is an MCP request, and sends nothing |

## How it works

- **Versions:** Vectra speaks 2026-07-28, 2025-11-25 and 2025-06-18. It tries the newest first, and falls back to `initialize`.
- Every message goes the same way as an HTTP request, so logins, cookies, [client certificates](client-certificates.md), redirects, the proxy and the timeout count. Before a secret goes to
  a new server, Vectra asks as in [Secrets and hosts](secrets-and-hosts.md).
- `{{variables}}` count in the URL, the headers, the login, the name and the arguments.
- A call needs no Connect before it. Without one, Vectra connects and looks for the tool first, to know which arguments it takes. The connection is used
  again until the URL, a header, the login or a setting changes.
- When a session is over, Vectra opens a new one, and gets the prompt or resource again. **It never calls a tool a second time by itself**: the server's 404 doesn't
  prove that the tool did nothing, and a second payment does harm. It says so, and Send calls it. Vectra ends sessions when the tab closes or the server changes.
- **The schema check** knows types, required and unknown fields, lists, enums, lengths and limits. It says where the problem is, and not the value.
- **What a server says isn't trusted.** One message can have 16 MB. A list can have 100 pages, 5,000 entries and 32 MB, and ends when a cursor comes again. An answer can have 1,000 parts.
  Links are only shown and never opened. Requests from the server get an error back, except `ping`.
- MCP's own headers, such as `Mcp-Session-Id`, can't be set in Headers. They don't go to another host after a redirect.
- The history keeps the server and the name, but no arguments. **Scripts** don't run for MCP.

### The file of a saved request

```toml
name = "Greet"
method = "MCP"
url = "{{host}}/mcp"

[body]
type = "mcp"
tool = "greet"
arguments = '''
{
  "name": "{{who}}"
}'''
```

`prompt = "review"` or `resource = "note:///a"` can be in the place of `tool`. A field that Vectra doesn't know, such as `command`, is an error.

## Checked

- Tests with prepared answers cover the versions, pages, limits, wrong answers, lost sessions, the secrets question, what doesn't fit, and the history.
- Tests over the network call every tool, a prompt and a resource of servers made with the official Go SDK 1.9.1, from the window's code, for all
  three paths of the test server. Another one connects to a server that wants a client certificate, after the question. They cancel an endless tool and check that the server stopped it.
- The pictures were looked at in the dark and light theme and at 640 points wide.
- Not checked: a server that somebody else runs, macOS, Windows, a screen reader, and the steps above by a person (a script did them in the installed program).

## Known problems

- There is no stdio, so a server that is a program can't be tested yet.
- Servers that only have the old HTTP+SSE transport of 2024-11-05 don't work, and Vectra says that they don't answer like an MCP server.
- Notifications are shown while a call or Connect runs. Vectra doesn't listen between calls, and has no subscriptions.
- Sampling, elicitation and roots are refused. A call that needs them ends.
- The schema check doesn't know `pattern`, `format`, `not`, `if` and `uniqueItems`. It says nothing about those.
- Sessions aren't ended when Vectra quits or crashes. The server ends them after its own time.
- A result whose values would take more than 256 MB of memory isn't read, and Vectra says so. Its text is still in the list of messages. It takes millions of values, or
  about a million lists in 16 MB.
- A server can close a stream early and expect a client to ask for the rest (`Last-Event-ID`). Vectra says that the stream ended without an answer.
- The command line, the runner, Postman export and "Code" don't take MCP requests.

## Where it lives

- `vectra/mcp/`: the client. `client.blood` has the connection, `offers.blood` the lists, and `answer.blood` the calls.
- `vectra/json_schema.blood`: the examples and the check of arguments.
- `vectra-app/mcp/`: the editor, the work on threads, and the answer. It shares its state and threads with `vectra-app/grpc/`.
- `testserver/mcp.go`: the servers to test against.
