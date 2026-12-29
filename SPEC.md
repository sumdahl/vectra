# Vectra

A full-featured, native desktop API client written in Blood. It should do what Postman does without the weight:
no Electron, no account, no cloud.

Status: draft spec, 2026-12-29. Only throwaway spikes have been built.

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
| Auth | Basic, bearer, API key (M2); OAuth 2.0 with PKCE, digest, AWS SigV4, client certificates (M3) | M2, M3 |
| Import and export | cURL and Postman v2.1 (M2); OpenAPI 3 (M3); code snippets (M3) | M2, M3 |
| Scripts and tests | Pre-request and test scripts in JavaScript with the common `pm.*` API | M4 |
| Runner | Run a folder with CSV or JSON data, plus a CLI for CI with JUnit output | M4 |
| Protocols | GraphQL, WebSocket, SSE, gRPC | M5 |
| Local servers | Mock server from saved examples, basic load test | M6 |
| Docs | Export a collection as Markdown or HTML | M6 |

**Replaced, not copied:** cloud sync and team workspaces become Git. Hosted monitors become the CLI in cron or CI.

**Not planned:** accounts, telemetry, an API marketplace, Flows, AI features.

## Architecture

Vectra follows Blood's own style guide and lexicon, like Venule. The main pattern is services and layers.

### Packages

A package exists only for a new permission, C code or an optional part. Everything else is a file or a plain subfolder.

| Package | Holds | Permissions |
|---|---|---|
| `vectra` | Request model, variables, auth, import, export, and the service definitions | None (`caps: []`) |
| `vectra.curl` | `Transport.Curl`, the libcurl shim | C code, network |
| `vectra.script` | `Scripts.QuickJs`, the quickjs-ng shim | C code only |
| `vectra.store` | `Collections.Files`, `Secrets.Files`, history | Files |
| `vectra-app` | Desktop windows, on Blood's `ui` | Wires the layers in `main` |
| `vectra-cli` | Command line and CI runner | Wires the layers in `main` |

Dependencies point one way: both programs use the packages, every package uses `vectra`, and `vectra` uses none of them.

### Services

| Service | Real layer | Test layer |
|---|---|---|
| `Transport`: sends a request, returns a response with timings | `Transport.Curl` | `Transport.Memory` |
| `Scripts`: runs a script against a request and response | `Scripts.QuickJs` | `Scripts.Memory` |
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

## Security rules

- Certificates are verified by default. Turning that off is per request and always visible.
- Credentials are dropped when a redirect goes to another host.
- Secrets are masked in history, exports and snippets.
- An imported collection never sends a request or runs a script by itself.

## Risks

| Risk | Evidence | Plan |
|---|---|---|
| libcurl from Blood | **Passed.** HTTP/2 and TLS 1.2 worked, an expired certificate was refused, timings returned | Use it |
| Native window on Linux | **Works, but starts slowly.** Blood's 1-window sample opened natively on Wayland, using 67 MB and almost no idle CPU. Five launches took 376 to 833 ms to show a window; the budget is 300 ms | Profile startup first in M0, before adding features |
| Installing `wgpu-native` | Blood refuses its headers from a private folder when `ui` is a normal dependency. The sample only built inside a copy of Blood's repository | Install v29 system-wide, then prove that Vectra itself builds with `ui`. First ticket in M0 |
| Large text in `ui`'s editor | Measured without a GPU: about 1 ms a frame at 36 KB, 5 to 7 ms at 369 KB, 85 ms at 3.8 MB. The budget is 16 ms | Use `ui`'s editor for request bodies. Build a read-only response viewer that lays out only the visible lines, in M0 |
| No right or middle click in `ui` | Its README | Menu buttons and shortcuts. Middle-click to close a tab needs a change in Blood |
| No input method on Wayland, no screen reader on Linux | Its README | Document it. Needs work in Blood |
| `ui.desktop` has no file dialogs on Linux | Its README | Use the XDG desktop portal |
| Blood is pre-alpha and breaks compatibility | Its README | Pin the version. Upgrade in separate pull requests |

## Milestones

Each one ends with a usable app and passing budgets.

- **M0 Foundations:** window, libcurl on a worker thread, response viewer, budget script.
- **M1 Send:** replaces `curl` for daily use.
- **M2 Organise:** replaces Postman for saved work. First public release.
- **M3 Connect:** advanced auth, OpenAPI, snippets.
- **M4 Automate:** scripts, tests, runner, CLI.
- **M5 Protocols:** GraphQL, WebSocket, SSE, gRPC.
- **M6 Serve:** mocks, load tests, docs. Then 1.0.
