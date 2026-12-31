# Dynamic variables

`{{$guid}}`, `{{$timestamp}}`, `{{$randomFullName}}` and Postman's other dynamic variables become made-up values when a request is sent. All
118 names of [Postman's list](https://learning.postman.com/docs/tests-and-scripts/write-scripts/variables-list/) work. Issue: #131.

**They are test data. Don't use `{{$randomPassword}}` or any other value for a real password or key.** They aren't made to be hard to guess.

## Try it

1. Run the test server: `(cd testserver && go run .)`. It prints its `http` address.
2. In Vectra, send a `POST` to that address with `/anything/{{$guid}}?t={{$timestamp}}` after it, and the JSON body
   `{"id": "{{$guid}}", "name": "{{$randomFullName}}"}`. The answer shows three values and the time. Both IDs differ.
3. Send it again. Every value is another one. The request and the history still have the names.
4. Press the code button. The code has the names too.
5. Change `$guid` to `$guidd` and send. Nothing is sent, and the message says "There is no dynamic variable $guidd".
6. Add a variable called `$guid` with the value `mine` to your environment, and send `{{$guid}}`. The answer has `mine`.
7. Add a script before the request: `console.log(pm.variables.replaceIn("{{$randomEmail}}"))`. The results show an address at an example domain.
8. Save an example with `{"id": "{{$guid}}"}` as its body, start the mock server and open its address twice. The ID changes.

## How it works

- They work in the URL, params, headers, body, form fields, GraphQL, logins, messages of WebSocket and gRPC, MCP calls, and
  `replaceIn` in scripts. The runner, the load test, the mock server, the command line and AI agents fill them in too.
- **Each place gets its own value**, also when the name is inside the value of another variable. To use one value twice, set a variable in a script
  before the request: `pm.variables.set("id", pm.variables.replaceIn("{{$guid}}"))`.
- **One send has one set of values.** A signature is made from what is really sent, and a digest login or a redirect sends the same values again.
- **Your own variable with the same name wins**, as in Postman.
- `$timestamp` is in seconds. `$randomInt` is from 0 to 1000. Dates look like JavaScript's, in UTC.
- Mail addresses, domains, URLs and pictures are always at or under `example.com`, `example.net` and `example.org`, so test data never reaches a
  stranger. The pictures don't exist there.
- An AI agent can't use one for the host of a saved request.
- Text that a client sends to the mock server is never read as a name.

## Checked

On Linux:

- Automated tests: all 118 names in Blood and in scripts, the form of common values, bank check digits, other values in each place and for each send, the user's
  own variable, unknown names, values inside values without end, secrets with a dynamic part, and the mock server.
- Over the network, with the Go test server: the window, a run, an AI agent, a digest login followed by a redirect with the same body each time, and an MCP
  session that goes on with a `{{$guid}}` in a header.
- By hand: a load test, where no two requests had the same value.
- 10,000 values in one request take about 0.25 s.

Not tested: macOS and Windows, and a comparison with a real Postman. The names and rules are from its documentation and its open source SDK.

## Known problems

- The words are our own short lists, so values repeat more often than in Postman. They are in English.
- `$randomLoremParagraphs`, `$randomLoremText` and `$randomLoremLines` can have line breaks, as in Postman. Inside a JSON text they make the body invalid.
- The history has names, not the values that were sent. It does that for every variable, because a value could be a secret.
- With one in the settings of an OAuth 2.0 login, no token is used twice.
- With one in the address of a gRPC server, the list of methods is loaded again for each call.
- When a secret variable has one in its value, such as `hunter2-{{$guid}}`, answers for AI agents hide the text around it, but not the made-up value,
  and not a part with fewer than 6 characters.
- Nothing offers the names while you type, as for all variables.
- At most 10,000 values in one request.

## Where it lives

`vectra/dynamic.blood` has the rules, `vectra/dynamic_words.blood` the words, `vectra/curl/dynamic_source.blood` the clock and random numbers, and `vectra/script/api.js`
the same for scripts.
