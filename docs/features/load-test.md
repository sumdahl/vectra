# Load test

Sends the requests of a collection or folder from many virtual users at once, and shows how long the answers take. Issue: #124.

**Use it only with servers that are yours, or whose owner agreed.** It can slow a server down or cost money.

## Try it

Start the Go test server first: `cd testserver && go run .` prints its addresses. `HTTP` below is the one under `http`. Save two requests in one
collection: `HTTP/delay/0.1` and `HTTP/status/503`.

| Step | What you should see |
|---|---|
| 1. Press **...** beside the collection, then **Run**, then **Performance** | Users, duration, ramp-up and delay |
| 2. Type 101 users and press **Run** | It says that the number has to be from 1 to 100, and nothing starts |
| 3. Type 20 users and 10 seconds, and press **Run** | A question with the number of users and the server's address |
| 4. Press Enter | Nothing. Only the button starts it |
| 5. Press **Start the load test** | Requests per second, the middle, 95 % and 99 % of the times, and the errors "Status 503", while it runs |
| 6. Open a request and send it meanwhile | Its answer comes as fast as usual |
| 7. Press **Running** at the left, then **Cancel** | It stops at once, and the numbers stay |
| 8. Press **Run again** | It asks again |

It passes when every step matches.

## From the command line

```sh
build/vectra-cli load FOLDER "Shop" --allow-host api.example.com --users 20 --seconds 30 --max-p95 300 --json
```

- **Every host that gets requests needs `--allow-host`.** Without it nothing is sent, and the message names the missing ones. A port that isn't the
  usual one belongs to the name, such as `localhost:8080`.
- `--ramp-up S` starts the users one after another, and `--delay MS` lets each user wait between two requests.
- `--max-middle`, `--max-p95`, `--max-p99` (milliseconds) and `--max-errors` (percent, usually 0) are limits. The exit code is 4 when one isn't kept.
- `--env`, `--var`, `--allow-scripts`, `--allow-file`, `--allow-secret-host`, `--allow-certificate` and `--cookies` work as with [`run`](cli.md).

## How it works

- Each user has its own cookies and its own connections, and sends the requests in order, again and again. Connections stay open between the requests
  of one user, and are never shared between different logins, cookies, secrets or client certificates.
- **It asks each time**, and names each host and the number of users. A request that would go to another host, also because of a script, isn't sent.
  Redirects aren't followed. 100 users and one hour are the most.
- No AI agent can start one: it isn't a tool of the MCP server or the assistant. A collection or a script has no way to ask for one.
- The rules for [secrets](secrets-and-hosts.md), files, certificates and scripts are those of the [runner](runner.md), for each request.
- A status from 400 on counts as an error, unless the request has tests. Then only they decide.
- A request that still waits when the time is up counts in the times if it waited longer than the middle, as if its answer had come then. So a server
  that stops answering can't look fast.
- **When the server stops answering, Vectra says so**, while the test runs and at the end, as in "The server stopped answering 2.2 s before the end". It is a
  missed limit on the command line, whatever the times are, and `silent_ms` in JSON. The rule: nothing came for a second, and every user that waits has
  waited at least twice as long as anybody ever did for the same request. Users who pause, run scripts or read an event stream don't count.
- A request that nobody got an answer to is named too ("No answer to Shop/Slow came"), when somebody waited for it for a second or more. It is a missed
  limit as well, and `never_answered` in JSON. Vectra can't tell then whether it is slow or hangs, so try a longer test.
- A user whose request got no answer waits 100 ms before the next one.
- Times are counted in a table of a fixed size, so they are up to 0.4 % off, and no body is kept.
  Only with scripts, which read them, each user keeps the body of its last answer. All users together may keep 512 MB then. So with 100 users, an
  answer of more than 5 MB counts as "Answer too large".

## Are the times right?

A time goes from the start of the request until the whole answer is there, as libcurl measures it. What Vectra does before and after it isn't in it.

Compared with `wrk` 4 on a computer with 12 processors, which also ran the server:

| Answer | Users | Vectra: middle, 95 %, 99 % | `wrk` |
|---|---|---|---|
| after 100 ms | 10 | 101.1, 101.1, 101.6 ms | 100.8, 101.1, 101.2 ms |
| after 100 ms | 100 | 100.6, 101.1, 101.6 ms | 100.7, 101.4, 101.9 ms |
| at once, 1 kB | 10 | 0.35, 0.97, 1.82 ms | 0.26, 0.78, 1.05 ms |
| at once, 1 kB | 100 | 3.1, 12.2, 18.5 ms | 2.0, 7.0, 10.4 ms |

- **When the server needs a few milliseconds or more, the times are right.** When it answers at once, thousands of times a second, answers wait for a
  free processor here, and the times are too long. Vectra sends about half as much as `wrk` then.
- Vectra says **"can't keep up"** when it needed 10 % or more of the users' time itself, or 30 % of all processors. The command line says it too,
  as `held_back` in JSON.
- **Scripts are slow here**, because each one runs in a program of its own: about 500 requests a second with one script each. With 100 users and answers
  after 100 ms, 17 % fewer requests were sent, and Vectra said so.

## Checked

- Automated tests: the question, the limits, hosts that weren't confirmed, redirects, kinds of errors, and the numbers of the table.
- Against the Go test server: 100 users really wait at the same time, Cancel takes less than 200 ms, and a request is sent meanwhile.
- Memory with large answers: at most 95 MB with 100 users who each got 10 MB again and again.
- A server that hangs after 200 and after 1,500 answers, with 10 users and with one, one that refuses connections, and healthy slow ones that aren't
  called silent: always 1.2 seconds, slow requests between quick ones, and a quiet event stream.
- A server that hangs, one that closes kept connections, and the end of the time during the TLS handshake, connecting and the body: over within 30 ms.
- Memory: 39 MB after 3 seconds and after 15, with 54,000 and 297,000 requests.
- The window: the slowest of 600 frames took 4 ms during a test at full speed, laid out and drawn without a graphics card.
- Pictures in both themes, also in a small window.
- **Not checked:** the steps above by a person (a script did them in the installed program), HTTP/2 under load, servers on another computer, macOS, and Windows.

## Known problems

- **On Windows there can be far fewer users than you ask for**, because each request that waits there keeps a place, about one for each processor.
  Vectra measures how many fit before each test, and shows the number in the window, on the command line and as `users` in JSON.
- When a server closes a kept connection without an answer, a GET, PUT, DELETE or another request that may be repeated is sent again on a new one, and
  counts once. A POST or PATCH is never sent again, because the server may have got it. It counts as "No connection".
  When the server had closed the connection before the request was sent, a new one is used, for a POST too.
- A server that changes its cookies with each answer gets a new connection each time.
- Requests that still wait when the time is up aren't in the number of requests. The result says how many there were.
- While a test runs, the times don't have the requests that still wait. When the server stops answering, a message says so, but only after a second or more.
- A silence of less than a second at the end isn't found. In a test of one second, only the times and the errors count.
- Each user keeps its own copy of the requests. 100 users with a collection of 3,000 small requests need about 440 MB.
- A data file, a graph, and a file with the results aren't there.

## Where it lives

`vectra/load/` is the engine, which only the window and the command line may use. `vectra/curl/kept.blood` keeps the connections. The window's part is
in `vectra-app/runner/`, and `vectra-cli/load.blood` is the command.
