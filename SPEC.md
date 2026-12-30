# Vectra

A full-featured, native desktop API client written in Blood. It should do what Postman does without the weight:
no Electron, no account, no cloud.

Status: approved 2026-12-29. Only throwaway spikes have been built. `DESIGN.md` says how it looks and behaves.

## Goals

1. **Fast.** The budgets below are release gates, checked by a script.
2. **Complete.** Postman users can import their collections and keep working.
3. **Yours.** Everything is a readable file on disk that works with Git.

| Budget, on the maintainer's laptop | Limit |
|---|---|
| Launch to first usable frame | 300 ms |
| Memory when idle with 1,000 saved requests | 150 MB |
| Any keypress or scroll to its frame | 16 ms |
| Open a 10 MB JSON response, without blocking the UI | 500 ms |
| Overhead added to a request, compared with `curl` | 5 ms |

## Features

| Area | Vectra 1.0 | Milestone |
|---|---|---|
| Requests | All methods, params, path variables, headers, cookies, redirects, timeouts, cancel | M1 |
| Bodies | JSON, text, XML, form, multipart with files, binary | M1, files M2 |
| Response | Status, timing breakdown, size, headers, pretty and raw views, search, save | M1 |
| Workspace | Tabs, collections, folders, history, unsaved-change recovery | M2 |
| Variables | Global, collection, environment and local scopes; secrets kept out of Git | M2 |
| Auth | Basic, bearer, API key (M2); OAuth 1.0, OAuth 2.0 with PKCE, JWT, digest, AWS SigV4, client certificates (M3). JWT with RS256 and ES256 is still open, because Blood 0.0.26 has no RSA or ECDSA | M2, M3 |
| Import and export | cURL and Postman v2.1 (M2); OpenAPI 3 (M3); code snippets (M3) | M2, M3 |
| Scripts and tests | Pre-request and test scripts in JavaScript with the common `pm.*` API | M4 |
| Runner | Run a folder with CSV or JSON data, plus a CLI for CI with JUnit output | M4 |
| Agents use Vectra | Every command in the CLI with JSON output, and a built-in MCP server | M2, then each milestone |
| Vectra uses AI | Optional assistant with any provider: Anthropic, OpenAI, Gemini, OpenAI-compatible services, or a local model | M4 |
| Protocols | GraphQL, WebSocket, SSE, gRPC, MCP | M5 |
| Local servers | Mock server from saved examples, basic load test | M6 |
| Docs | Export a collection as Markdown or HTML | M6 |
| More protocols | Socket.IO, MQTT, SOAP | M7 |
| API design | Edit OpenAPI files, check them, and compare them with collections | M7 |
| Capture | Record requests through a local proxy | M7 |
| Automation | Scheduled runs on this computer, visual flows, response visualisations | M7 |

**The goal is everything Postman can do, without its cloud.** Features that need Postman's servers get a local equivalent: Git
replaces cloud sync and team workspaces, and scheduled local runs and the CLI in CI replace hosted monitors. When Postman has
a feature that isn't listed here, add it to a milestone instead of leaving it out.

**Not planned:** accounts, telemetry and a public API marketplace, because they need a hosted service.

## Architecture

Vectra follows Blood's own style guide and lexicon, like Venule. The main pattern is services and layers.

### Packages

A package exists only for a new permission, C code or an optional part. Everything else is a file or a plain subfolder.

| Package | Holds | Permissions |
|---|---|---|
| `vectra` | Request model, variables, auth, import, export, and the service definitions | None (`caps: []`) |
| `vectra.curl` | `Transport.Curl`, the libcurl shim | C code, network, files that the user allowed |
| `vectra.oauth` | `Transport.SignedIn` and `Tokens`: gets, keeps and refreshes OAuth 2.0 tokens | Listens on this computer, opens the browser |
| `vectra.script` | `ScriptEngine.QuickJs`, the quickjs-ng shim | C code only |
| `vectra.store` | `Collections.Files`, `Secrets.Files`, history | Files |
| `vectra.mock` | `MockServer.Thread`: answers with saved examples, on Blood's `http` | Listens, on this computer unless the user allows more |
| `vectra-app` | Desktop windows, on Blood's `ui` | Wires the layers in `main` |
| `vectra-cli` | Command line, CI runner and MCP server | Wires the layers in `main` |
| `vectra.load` | `LoadTest.Curl`: the load test. No package for agents may use it | Starts threads, network through `vectra.curl` |
| `vectra.agent` | `Toolbox`: what an AI agent or a model can do, for the MCP server, `vectra-cli ask` and the window | None (`caps: []`) |
| `vectra.assistant` | `Conversation`: talks to AI providers through `Transport`. The caller runs the tools | None (`caps: []`) |

Dependencies point one way: both programs use the packages, every package uses `vectra`, and `vectra` uses none of them.

### Services

| Service | Real layer | Test layer |
|---|---|---|
| `Transport`: sends a request, returns a response with timings | `Transport.Curl` | `Transport.Memory` |
| `ScriptEngine`: runs a script against a request and response | `ScriptEngine.QuickJs` | `ScriptEngine.Memory` |
| `Collections`: loads and saves collections | `Collections.Files` | `Collections.Memory` |
| `Secrets`: reads and writes secret values | `Secrets.Files` | `Secrets.Memory` |

Time and randomness use Blood's own `std.sys` services, so tests can fix them. Only `main` and tests choose a layer.

### Desktop app

- One `State`, one `Msg` enum, `draw(state)` and `on(state, msg)`. `draw` never changes state or does I/O.
- Each area, such as the sidebar, request editor or response viewer, has its own state, messages and draw function in
  one folder. The root only routes messages.
- `on` queues slow work for a worker and returns. The worker sends its result through a bounded channel and wakes the
  window. Each send has an id, so the result of a cancelled or older send is dropped.

### Code rules

- Make wrong states impossible: a send is `Idle`, `Sending`, `Done` or `Failed`, never several `bool` fields.
- Failures are typed and listed in `fails`. Handle them where the user can act on them, and never hide them.
- Keep C shims thin: no logic, no Blood pointers kept after a call, and one owner that closes each handle.
- Name files after what they hold. No `util`, `helpers` or `common`.
- Tests sit beside the code in `*_tests.blood`, named as sentences. Parsers and importers also get property tests.
- Add a service, option or package when something needs it, not before.

### Decision 1: libcurl for networking, not Blood's `http`

Blood's client can't test every API. Its TLS supports only 1.3, has no client certificates and is unaudited. Its
dialer uses only IPv4. libcurl covers these, plus HTTP/3, proxies and per-phase timings. The cost is one C dependency
and a small C shim. Blood's `http` still suits the mock server.

### Decision 2: quickjs-ng for scripts

Postman scripts are JavaScript, so imported tests need a JavaScript engine. Imported scripts are untrusted: no file
or process access, and limits on memory and time.

### Decision 3: one text file per request

Collections are folders of TOML files, so Git diffs stay small. Secret values live in a separate file that Git ignores,
readable only by the user. An OS keyring can come later: `ui.desktop` has no Linux support for one.

### Decision 4: test against a Go server

Vectra is tested against a real API server that shares no code with it. If both sides used Blood's networking, the same bug
could hide on both. The server is a small Go program in `testserver/`. It is only for tests and never ships with Vectra.

| Needed for | Source |
|---|---|
| Methods, headers, cookies, redirects, forms, uploads, delays, compression, streaming, basic, bearer and digest auth, SSE, WebSocket echo | [`go-httpbin`](https://github.com/mccutchen/go-httpbin), used as a library |
| TLS 1.2 and 1.3, HTTP/2, expired, untrusted and wrong-host certificates, client certificates | Go's standard library |
| Stalled, cut-off and malformed responses, bodies of 10 MB and more | Our own handlers |
| OAuth 1.0, OAuth 2.0, JWT, AWS SigV4 | Added in M3, with established Go libraries |
| GraphQL | Added in M5, with an established Go library |
| gRPC | Added in M5: the test service of `google.golang.org/grpc`, with reflection |

- Add an endpoint in the ticket that needs it, not before.
- It listens only on this computer, on free ports that it prints when ready. It makes its certificates at start, so no
  private key is in Git.
- Fast tests of the window and the core still use `Transport.Memory`. Only transport and end-to-end tests need Go.

### Decision 5: built for agents from the start

**Agents use Vectra.** Everything a person can do is a `Command`: a closed enum in `vectra`, with typed arguments, a typed
result and typed failures. The window, the CLI and the MCP server all run the same commands, so a feature reaches agents when it
reaches people. A test fails if a command is missing from the CLI or the MCP server.
One thing is left out on purpose: a load test isn't a `Command`, so that no agent can start one.

- The CLI prints JSON with `--json`, uses documented exit codes, and never asks a question when it has no terminal.
- `vectra-cli mcp` serves the commands over standard input and output, using Blood's `mcp` package. It opens no network port.
- Collections are plain text files, so an agent can also read and edit them directly.
- Large responses are returned in parts, with their full size, so they don't fill an agent's context.

**Vectra uses AI.** An optional assistant can write requests and tests, explain failures and run multi-step work with the same
commands. `vectra.assistant` writes two formats: Anthropic's, and the OpenAI-compatible one, which also covers Gemini and local servers such as
Ollama. The user picks the provider, the model and the address. No provider is built in as the default.

### Decision 6: how work runs at the same time

- One thread owns the window and all of its state. It never waits for the network, a file or a script.
- Eight workers send requests. They take jobs from a bounded queue, and a full queue refuses a new send with a message.
- Threads share only queues and a small locked table of running sends. No lock is held during a send.
- Each send has its own id and cancel handle. A result whose id isn't the current one is dropped, so an older or cancelled send
  can't replace a newer one.
- The window looks for results only while a send is running, because Blood can't wake a window from another thread on Windows.
- Closing the window cancels every send and waits for the workers, so none is left running.

## Threat model

| Untrusted | It could try to | Defence |
|---|---|---|
| A server's response | Fill memory, freeze the window, or attack the screen that shows it | Size limit, a limit on the memory to read it (below), work outside the window's thread, only visible lines laid out, text shown as text |
| A redirect | Collect credentials, or reach a local file | Credentials dropped for another host, only `http` and `https` |
| An imported collection, cURL command or OpenAPI file | Run code, send a request, or write outside its folder | Parsed without running anything, scripts not trusted until allowed, file names made safe, depth and size limits |
| A path in a request that somebody else wrote | Send a private file to a server | Asked for each file, collection and host, with its real path. Never for an agent |
| An address in a request that somebody else wrote | Collect the value of a secret variable | Asked for each secret, collection and host, unless the user typed the host. Kept outside the workspace |
| A request in a workspace that somebody else wrote | Use the cookies or tokens that the user has for a site | Each workspace has its own. It is recognised by its place on the disk, never by a file in it. Only the user can give them to a folder that moved |
| A script | Read files, reach the network, or never end | No files or network of its own, time and memory limits |
| A variable's value | Add a header or change the request | Line breaks refused in the method, URL and headers |
| Someone reading the Git repository | Find secrets | Secret values kept outside the collection. A saved example is searched for them, and shown before it is written |
| A web page, while a mock server is on | Read the examples, also by letting its own name point to this computer | A wrong `Host`, another `Origin` and `Sec-Fetch-Site` are refused before the body is read. The user can let web pages in |
| A client of a mock server | Use up memory or connections, read secrets, or run a script in the browser with text from the path | Limits for connections, sizes and time. Secret variables keep their names unless the user allows it. Text from a request is escaped, never expanded, and pages are sandboxed |
| Text read by an AI agent | Give it instructions | Treated as data. Sending and changing need permission |

### What a response may cost

A few bytes can become a value that needs more than 100 times as much memory. So what Vectra reads from a server has a limit on memory, not only on size.
`vectra-app/memory_tests.blood` measures each with the worst texts that we know. Over a limit, Vectra says so and the text can still be read.

| What reads it | Memory at most, above the response itself |
|---|---|
| The viewer | 8 times the size of the response, and 256 MB for the formatted text. About 1 GB for 100 MB, which is the default limit of a response |
| Values of JSON: MCP, OAuth, hiding secrets in events, and looking for them in an example | 256 MB for each text, counted before it is read (`vectra/json_limit.blood`) |
| A GraphQL schema | 500,000 names. About 80 MB and the text of its descriptions |
| Looking for secrets that are spread over events | 500,000 values. About 300 MB with the values of the event that is read |
| A gRPC message | 64 MB, 1,000,000 fields and 256 MB of JSON |
| A model's answer | 16 MB, and 150 MB to read it |
| A script | 200 MB of JSON, and 450 MB to write it. Its own process has the limit of the script |

## Security rules

- Certificates are verified by default. Turning that off is per request and always visible.
- Credentials are dropped when a redirect goes to another host.
- A secret goes to a host only after the user typed or allowed that host. A command line in CI sends secrets to the hosts in its workspace. An agent sends them only to
  hosts that a flag names.
- Secrets are masked in history, exports and snippets.
- An imported collection never sends a request or runs a script by itself.
- AI is off until the user adds a provider. Nothing goes to a provider except what the assistant's panel shows.
- Secret values never go to a model or an MCP client. They see the variable's name.
- API responses, imported files and tool results are untrusted text. They can't grant permission or change these rules.
- The assistant asks before it sends a request, changes a file or deletes anything. The user can allow reads, or one host, for a
  session. Deleting always asks.
- `vectra-cli mcp` is read-only by default. Sending and changing need a flag when it is started, and hosts can be limited.

## Risks

| Risk | Evidence | Plan |
|---|---|---|
| libcurl from Blood | **Passed.** HTTP/2 and TLS 1.2 worked, an expired certificate was refused, timings returned | Use it |
| Native window on Linux | **Passed.** A two-button test app opened natively on Wayland in 115 to 152 ms over 5 launches, using 68 MB. Blood's sample checklist took 376 to 833 ms with another build of the graphics library; the cause of the difference isn't known | Measure startup in M0 and on every change after that |
| Installing `wgpu-native` | **Passed.** With v29 installed system-wide, a separate project using `ui` builds in about 8 seconds | Document it as a build requirement |
| Large text in `ui`'s editor | Measured without a GPU: about 1 ms a frame at 36 KB, 5 to 7 ms at 369 KB, 85 ms at 3.8 MB. The budget is 16 ms | Bodies, GraphQL and scripts use Vectra's own code editor (`vectra-app/code_editor`), and responses a read-only viewer. Both lay out only the visible lines, and share rows, caret and colours |
| No input method on Wayland, no screen reader on Linux | Its README | Document it. Needs work in Blood |
| `ui.desktop` has no file dialogs on Linux | Its README | Use the XDG desktop portal |
| Blood is pre-alpha and breaks compatibility | Its README | Pin the version. Upgrade in separate pull requests |

## Milestones

Each one ends with a usable app and passing budgets.

- **M0 Foundations:** window, libcurl on a worker thread, response viewer, budget script.
- **M1 Send:** replaces `curl` for daily use.
- **M2 Organise:** replaces Postman for saved work, with the CLI and MCP server for the same commands. First public release.
- **M3 Connect:** advanced auth, OpenAPI, snippets.
- **M4 Automate:** scripts, tests, runner, AI assistant.
- **M5 Protocols:** GraphQL, WebSocket, SSE, gRPC, and testing MCP servers.
- **M6 Serve:** mocks, load tests, docs.
- **M7 Parity:** the remaining Postman features. Then 1.0.
