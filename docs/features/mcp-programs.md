# MCP servers that are programs

Starts an MCP server as a program on this computer (stdio), after you allowed exactly that program, and calls it like one over HTTP.
Issue: #119. What calls, lists and answers do is in [Testing MCP servers](mcp-servers.md).

**It only works on Linux.** On macOS and Windows, Vectra says so and starts nothing, because it can't make sure there that everything ends.

## Try it

Build the test server with `(cd testserver && go build -o /tmp/testserver .)`, and open a folder in Vectra.

| Step | What you should see |
|---|---|
| 1. Press Ctrl+T, pick MCP beside the URL, open Server and pick Program | Fields for the command, the folder, the arguments and the environment, with `PATH` and `HOME`. The URL's place says what runs |
| 2. Type `/tmp/testserver` as the command, `mcp` as the argument, and press Connect in Call | "Start this program on your computer?" with the path, each argument in quotes, the folder and the environment. Nothing runs: `pgrep -af testserver` |
| 3. Scroll down, and press Allow and connect | "7 tools, 3 prompts, 4 resources", and "ready to greet" in Messages, which the program wrote to its error output |
| 4. Call `greet` with `{"name": "Ann"}` | "Hello, Ann", without a question |
| 5. Call `slow` with `{"name": "x", "count": 0}`, and press Cancel. Then call `greet` again | It stops at once, and the same program answers |
| 6. Add an argument, and send | The question again |
| 7. Write `{{who}}` in an argument, with a variable `who`. Allow it, change the variable, and send | The question shows the value, and comes again after the change |
| 8. Do the same with a secret variable | Nothing starts, and it says that a secret can't be used there |
| | Write it as the value of an environment variable instead: the question has `{{who}}` and the name of the secret, never the value. It comes again after a change |
| 9. Press Stop the program in Server | `pgrep -af testserver` finds nothing after about 3 seconds |
| 10. Send, and close the tab. Send in another tab, and quit Vectra. Send, and run `kill -9` with the number of Vectra's process | Each time, nothing is left after about 4 seconds |
| 11. Save the request, quit Vectra, open it again and send | No question. The collection's file has the command, and nothing about the permission |
| 12. Press Ask again in Server, and send | The question again |
| 13. Copy the workspace's folder, open the copy, and send | The question: the permission doesn't come with the files |
| 14. Run `vectra-cli send-saved WORK "COLLECTION/REQUEST"` | It says that only Vectra's window can send this, and starts nothing |

## What you allow

Vectra asks before it starts anything, and shows all of it. The answer counts for exactly:

- the full path that was found, and the file behind it when it is a link,
- every argument, the full path of the folder, and every name in the environment,
- every value that is written in the request, after `{{variables}}` were filled in,
- the names of the secrets that the call itself sends to the program. One more asks again.

**Where it is kept:** in `trusted-scripts.json` in Vectra's settings folder, for one collection in one workspace. It has a hash of the above, and never the
values. It is never in the collection. In a tab without a collection, it counts until the tab closes.

**Secrets** can only be in the values of the environment. Anywhere else, whoever shared the folder could hide what really starts behind a name, and other users of
the computer can read the arguments of every program, with `ps`. The question says that it doesn't show the value.

**Characters that nobody can see**, such as a space without a width, have a `�` in the question.

**What it can't cover:**

- **A program that changed after you allowed it.** Vectra compares paths, not contents. An update of the program doesn't ask again.
- **What the program loads.** `python3 server.py` is allowed as `python3` with that argument. A pull can bring another `server.py`. The same is true for a program
  that is itself in the workspace.
- **What it downloads.** `npx -y some-server` can fetch a newer version each time. Name the version, such as `some-server@1.2.3`, and even then its dependencies can change.
- **Values of this computer.** A row without a value, such as `PATH`, gets what Vectra has. When that changes, Vectra doesn't ask, unless it finds the command
  somewhere else then.
- **What a variable means.** `NODE_OPTIONS`, `BASH_ENV`, `LD_PRELOAD` and others make a program load code. The question shows them, but doesn't explain them.
- **What it does.** It isn't in a sandbox. It can read and change your files and use the network, as every program that you start.

## How it works

- **Only the window starts programs**, after a click on Allow. `vectra-cli`, its MCP server, `ask`, the runner and the assistant refuse these requests. Scripts
  don't run for MCP. `vectra-cli` doesn't contain the code that starts programs. A request that the assistant wrote asks like every other one.
- **No shell** is in between. Each line of the arguments is one argument, and `$`, quotes and `;` mean nothing.
- **The environment** has only what the request names. A program that needs `PATH` or `HOME` has to have them in the list.
- **The folder** starts at the workspace. Empty is the workspace itself, and `~` your home folder.
- **One program for each tab.** It runs between calls. It ends with Stop, when the tab closes, when another one or an address takes its place, and with Vectra.
- **Ending:** Vectra starts itself a second time as a small guard, and that starts the program. The guard begins to end it when the connection closes, when Vectra
  tells it to with `SIGTERM`, or when its parent changes, which means that Vectra is gone. It waits 2 seconds, sends `SIGTERM`, waits 1 second more, and then sends
  `SIGKILL` until nothing is left.
- **Whom it signals:** only its own children. On Linux, a process whose parent ended becomes a child of the guard, so one that starts its own session doesn't get away,
  and what a child started comes next. The number of a child can't belong to another process before the guard takes its result.
- **Error output** and lines that aren't messages are in Messages with a `-`. What it writes between two calls is shown with the next one.
- **Older servers:** without an answer to the newest version within 10 seconds, Vectra tries `initialize`. If the program ended at that question, it is started
  once more.
- Headers and logins of the request don't go to a program.

| Limit | |
|---|---|
| One line of output | 16 MB |
| Waiting for a program that doesn't read | 32 MB, and the timeout of the request |
| Error output that is kept until it is shown | 1 MB |
| Notes in one call | 1,000 and 256 KB, and 4 KB for one |
| Arguments, and names in the environment | 100 each, and 32 KB in all |

### The file of a saved request

```toml
name = "Greet"
method = "MCP"
url = ""

[body]
type = "mcp"
tool = "greet"
arguments = '{"name": "Ann"}'
command = "npx"
args = ["-y", "some-server@1.2.3", "--root={{root}}"]
folder = "tools"
env = [{ name = "PATH", value = "" }, { name = "TOKEN", value = "{{token}}" }]
```

## Checked

On Linux:

- Tests start real programs through the real guard: one that ignores `SIGTERM` with a child, one that starts its own session, one with a name that isn't text, one that
  keeps the pipe to Vectra open, one that becomes another process every half a millisecond, one that never answers, never reads, ends early, writes without an end, and
  writes one line without an end. Nothing is left after the tab
  closed, or after the part of Vectra that runs programs closed, as on a normal quit. A real window wasn't quit by hand with a program running.
- A test from outside kills Vectra's side with `SIGKILL`, also while the program keeps the pipe open, sends `SIGTERM` to the guard, and looks for what is left.
- The window's code calls the official Go SDK's server as a program, for all three groups of versions: lists, tools, a picture, progress and Cancel. Another test has
  an older server that ends at the first question and asks Vectra something.
- Tests change each part of what was allowed, and look for the question. They check that a copy of the workspace asks, and that no value is in the question or the list.
- Tests call `send-saved`, `run`, the tools of `vectra-cli mcp`, `ask`, the runner and the assistant with such a request, and with every flag that allows something.
- The pictures were looked at in the dark and light theme and at 640 points wide.
- For macOS and Windows, only that the code compiles. Not checked: linking and the message there, servers such as those from npm, using it by hand, and a screen reader.

## Known problems

- macOS and Windows aren't supported. macOS can't catch a process that leaves its group. On Windows, a program that never reads could stop a thread for good.
- The guard isn't a wall. A program runs as you, so one that wants to stay can: one that kills or stops the guard, uses `setuid`, or asks another service such as systemd or Docker to start something leaves that behind.
- The permission for a program covers its path and not its contents, as above.
- Only the program itself and what lost its parent get `SIGTERM`. What is still below another process gets `SIGKILL` when it comes to the guard late.
- What a program writes is shown as it is, as with every answer, also when it has a secret in it.
- Between calls, Vectra doesn't read. A program that writes a lot then has to wait until the next call.
- The hash in `trusted-scripts.json` is made from the values, also of secrets. Someone who can read that file could test guesses of a short secret.

## Where it lives

- `vectra/program/`: `plan.blood` is what is allowed, `running.blood` talks with the programs, `guard.blood` ends them, and `transport.blood` carries MCP's messages.
- `vectra/mcp_program.blood`: the program in a request. `vectra-app/mcp/program_editor.blood` and `asked_program.blood`: the editor and the question.
- `scripts/program_server.py` and `scripts/test_program.py`: badly behaved programs, and the test from outside.
