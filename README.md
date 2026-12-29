# Vectra

A fast, native desktop API client, written in [Blood](https://github.com/anomalyco/blood). It aims to do everything Postman
does, without the cloud, the account or the weight.

**It is early**, and nobody has tested it by hand yet. Today it edits and sends HTTP requests in tabs, keeps collections and environments as files in
a folder, imports from Postman and OpenAPI, writes GraphQL requests with the server's schema, calls gRPC methods, tests MCP servers over HTTP, connects to WebSocket servers, shows server-sent events as they arrive, runs whole collections, runs load tests, exports collections as documentation, keeps examples of answers, answers with them as a mock server, and lets shells, CI and AI agents use the same requests and run their tests. [`SPEC.md`](SPEC.md) has the plan, [`DESIGN.md`](DESIGN.md) the
interface, [`docs/features`](docs/features/README.md) what works today, and [`docs/milestones`](docs/milestones/README.md) how to test it.

## Build it

You need [Blood](https://github.com/anomalyco/blood) 0.0.26, and:

| Platform | Also install |
|---|---|
| Linux | libcurl 7.87 or newer, quickjs-ng 0.18, Clang 19 or newer, a Vulkan driver, `wgpu-native` v29, and the development packages for Wayland, XCB, xkbcommon, FreeType, HarfBuzz and Fontconfig |
| macOS (Apple silicon) | Xcode Command Line Tools 16.3 or newer, and quickjs-ng 0.18 |
| Windows | Nothing more is known to be needed. Blood calls its Windows support experimental, and Vectra hasn't been tried there by hand |

On Arch Linux:

```sh
sudo pacman -S --needed curl quickjs-ng clang lld wayland libxcb libxkbcommon libxkbcommon-x11 freetype2 harfbuzz fontconfig
yay -S wgpu-native
```

If your system has no quickjs-ng 0.18 package, `sudo ./scripts/install_quickjs.sh` builds the official release into `/usr/local`.

Then, on Linux, install it for your user, with an entry in the application menu:

```sh
./scripts/install.sh           # into ~/.local, without root. The first time takes a few minutes
./scripts/install.sh --remove  # removes it, but not your settings or collections
```

Or work on it:

```sh
blood run vectra_app.main  # run it
mkdir -p build && blood build vectra_app.main --release -o build/vectra
./scripts/check.sh  # check types, run the tests, and lint
```

`vectra-cli` sends requests from a shell, and is an MCP server for AI agents. See [Command line and AI agents](docs/features/cli.md). [The assistant](docs/features/assistant.md) asks a model of your choice inside the window, and shows each request before it is sent.

`./scripts/budgets.py` measures launch, memory, idle processor use, sending, typing and a 10 MB response against the limits in `SPEC.md`, in about a
minute. It needs a Hyprland desktop for now. `./scripts/screens.sh` draws every screen into picture files.

The network tests also need [Go](https://go.dev), because they run against the server in [`testserver`](testserver/README.md).
