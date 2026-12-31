# Mock server

Answers requests with the [saved examples](examples.md) of a collection, for a server that isn't finished or can't be reached. It runs on your computer, from the window or with `vectra-cli mock`. Issue: #125.

## Try it

Start with an open workspace that has a collection `Shop` with a request `GET {{host}}/users/{{id}}`, and save an example of it with the body `{"id": "{{id}}", "key": "{{token}}"}`. Make a **secret** variable `token` with the value `abc-12345` in the collection.

| Step | What you should see |
|---|---|
| 1. Press **Mock** on the row of the collection | The options. Nothing is started yet |
| 2. Press **Start** | "On", the address `http://127.0.0.1:4010`, and how many examples it has. The rail says "Mock on" |
| 3. Press **Copy**, and run `curl http://127.0.0.1:4010/users/42` | `{"id": "42", "key": "{{token}}"}`. The secret isn't filled in. The request is in the list, with its example |
| 4. Press **Hide**, and send `http://127.0.0.1:4010/users/7` from a tab | The same with `7`. The server goes on while you work |
| 5. `curl -X DELETE http://127.0.0.1:4010/users/42` | A 404 that names the closest examples, and says "it answers GET" |
| 6. `curl -H "x-mock-response-code: 500" http://127.0.0.1:4010/users/42` | A 404 that says "its status is 200". After you save an example with the status 500: that one |
| 7. `curl -H "Host: evil.test" http://127.0.0.1:4010/users/42` | 421, and no example |
| 8. In a browser, open `https://example.com`, and type in its console `fetch("http://127.0.0.1:4010/users/42").then(r => r.text()).then(console.log)` | An error. The list has the request with 403, or nothing when the browser itself stopped it |
| 9. Press **Stop**, and run the `curl` of step 3 | It can't connect |
| 10. Tick **Fill in secret variables**, set the delay to 2000, press **Start**, and run it again | After two seconds, `abc-12345` is in the answer |
| 11. Stop. Tick **Let other computers use it** and press **Start** | A warning. Enter doesn't confirm it, and **Cancel** starts nothing |
| 12. Start one without that, and quit Vectra. Run the `curl` | It can't connect |
| 13. `build/vectra-cli mock FOLDER Shop --port 4010` | The address, then a line for each request. Ctrl+C stops it |

It passes when every step matches. Steps 7 and 8 matter most.

## On the command line

```sh
build/vectra-cli mock FOLDER Shop --port 4010 --env Local
```

`--var`, `--delay`, `--match-header`, `--match-body`, `--fill-secrets`, `--allow-web-pages` and `--allow-others` are the options of the window. With `--json`, the address and each request are lines of JSON. Without `--port`, any free port is used.

## Which example answers

As [Postman documents it](https://learning.postman.com/docs/design-apis/mock-apis/matching-algorithm/):

1. Only examples with the method of the request.
2. The headers `x-mock-response-name` and `x-mock-response-code` pick by name or status.
3. The path. An exact one is best, then one with another slash at the end or other capitals, then one with a variable, then one where only a part that looks like an ID differs.
4. The params. The more that are the same, the better.
5. Headers and the body, if you ask for it here or with `x-mock-match-request-headers` (names with commas) and `x-mock-match-request-body: true`.
6. The best one. Of several, the first with status 200, or else the first in the collection.

A variable without a value, such as `{{id}}`, fits any part of a path, and can be used in the answer. Other `{{variables}}` come from the collection, the environment and the globals, as they are saved.

**Where Vectra differs from Postman:**

- A path that is only similar doesn't count. The 404 names the closest examples instead.
- Examples have no IDs here, so `x-mock-response-id` gives a 404 that says so, and "the first" is by the order in the collection.
- Postman doesn't say how many points params and a body are worth. Ours can differ in close cases.
- `:id` fits any part too. `v2` isn't seen as an ID.
- JSON bodies are the same whatever their order and spaces.
- Text from the path is escaped for JSON, HTML and XML, and never read as a variable.
- Secret variables keep their names.
- No private servers with an API key.

## What is safe, and what isn't

- **Only this computer** can connect, unless you allow more. There is no password then, and Vectra warns.
- **Every program and every user of this computer** can use it, because it has no password. Don't fill in secrets on a computer that you share.
- **Web pages can't read it.** A `Host` other than `127.0.0.1` or `localhost` gets 421, so a page can't let its own name point to your computer. A request that a browser marks as coming from another site gets 403, before its body is read. With **Let web pages use it**, every open page can read the examples.
- A saved page that you open runs as a site of its own, so it can't reach the cookies of other programs on this computer. `Clear-Site-Data` in an example isn't sent, because it would clear them.
- **Nothing starts by itself.** A collection can't ask for a server. Scripts and the tools of AI agents have no way to start one. An agent that can run any command on your computer can run `vectra-cli mock` too.

| Limit | Value |
|---|---|
| Connections at once. More have to wait | 64 |
| Head of a request | 8 KB and 32 headers |
| Body of a request | 4 MB. 1 MB if it is compared |
| Time for a request, also for an idle connection | 15 s, or 5 s without a new byte of a body |
| Time to read an answer | 15 s |
| Delay | 60 s, with 32 answers waiting at once |
| Requests in the window's list | The last 5,000 |

## Checked

On Linux:

- With real connections: stopping with an idle client, half a head, half a body, a client that doesn't read, and 20 that wait for a delay, and then starting on the same port.
- With `curl`, `vectra-cli send` and raw sockets (`scripts/test_mock.py`): matching, headers, secrets, a wrong `Host`, other origins, requests that are too large, malformed or ambiguous, 40 clients that send half a request, a port that is taken, and that it doesn't listen on the computer's other addresses.
- With Chromium, by hand: a page on another port, also one whose name points to this computer, couldn't read an answer with `fetch`, a picture or a frame. With web pages allowed, it could.
- The window: starting, the copied address, stopping, stopping before it started, a deleted collection, and the warning.

**Not checked:** Windows and macOS, other browsers, Postman's own answers to the same requests, a real second computer, and the steps above by a person (a script did them in the installed program).

## Known problems

- 64 clients that connect and say nothing hold up everybody else for up to 15 seconds. Only programs on this computer can do that, unless you allow more.
- Methods other than GET, HEAD, POST, PUT, DELETE, PATCH, OPTIONS, TRACE and QUERY get 501. A HEAD needs an example of its own.
- Requests that Blood's `http` refuses, such as one with a broken `%` in its path, a path with `%2F` and more than 12 parts, or a head that is too large, aren't in the list.
- Changes to the collection count after Stop and Start.
- Multipart bodies can't be compared, because their boundary is new each time.
- When `vectra-cli mock` is ended with Ctrl+C, Linux can keep the port for a few milliseconds more. Stop in the window waits until it is free.
- One server at a time in each window. Run `vectra-cli mock` for more.

## Where it lives

- `vectra/mock.blood`: which example answers, and what is refused. No network
- `vectra/mock/server.blood`: the server, its limits and its threads
- `vectra-app/mock/mock_screen.blood`: the screen
- `vectra-cli/mock.blood`: the command
