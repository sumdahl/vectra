# GraphQL

Writes GraphQL requests: a query, its variables, and the server's schema to browse, search and check the query with. Issue: #48.

## Try it

Start the test server and Vectra as in [Sending](sending.md). `HTTP` is the `http` address it prints.

| Step | What you should see |
|---|---|
| 1. Type `HTTP/graphql`, open Body and choose GraphQL | The method becomes POST. A query editor and a variables editor, side by side |
| 2. Press Fetch schema | The number of types, and a list that starts with Query and Mutation |
| 3. Open Query, and press `user` | `user(id: "")` is in the query, with the caret between its braces. The list shows the fields of User |
| 4. Press `name`, and write `1` between the quotes. Send | The answer has Ada |
| 5. Change `name` to `nam` | It is underlined, and the line below says that User has no field nam |
| 6. Press Ctrl+Z until the query is empty | Each step is taken back |
| 7. Search for `title` | `Post.title`. Pressing it says that the query has no place for it, unless it has a post |
| 8. Write `{ broken }` and send | "200 OK", and "1 GraphQL error" beside it |
| 9. Write `{"id": }` as the variables and send | Nothing is sent, and the window says why. The line below the variables says where the mistake is |
| 10. Send to `HTTP/graphql/private`, and fetch its schema | "a token is needed". With the bearer token `graphql-token` in Authorization, the schema arrives |
| 11. Fetch the schema of `HTTP/graphql/hidden` | It says that there is no schema |
| 12. Fetch the schema of `HTTP/graphql/large`, and type in the query | More than 5,000 types. Typing isn't slower. The server needs a few seconds the first time |
| 13. Make the window narrower than about 850 points | The editors are below each other. The schema takes their place while it is shown |
| 14. Save the request, close its tab and open it again | The query and variables are the same |

It passes when every step matches.

## Checked

Automated tests on Linux:

- A request with any text as its query and variables opens and saves without a change, also after its schema was fetched and browsed.
- It is always sent with POST and a JSON body. Variables that aren't a JSON object stop the send.
- The schema is asked for with the request's own auth and headers, and it isn't added to the history.
- Unknown fields and types are found with aliases, arguments, fragments, directives, comments, strings and Vectra's `{{variables}}`.
  3,000 random texts and 200,000 nested fields don't break it.
- A field goes in the place closest to the caret, isn't added twice, and leaves a query that the schema accepts.
- Choosing a field works with the keyboard alone, at 1280 and 640 points wide.
- Against the Go test server, which uses graph-gophers/graphql-go: a query made only by choosing fields, variables, errors with status 200,
  a wrong token, a hidden schema, and a schema with 5,000 types.
- Drawn with the real renderer at 1280, 1000 and 640 points. The schema at 1280 and 1000, the editors at 640 and the errors at 640 were
  looked at.

`./scripts/budgets.py graphql`, on the maintainer's laptop, 2026-12-29, with a schema of 5,000 types with 20 fields each and a query of
100 KB, from the key to the drawn frame:

| | Middle | Worst | Limit |
|---|---|---|---|
| Typing in the query, 200 keys | 9.1 ms | 11.5 ms | 16 ms |
| Typing in the search, 7 keys | 6.2 ms | 7.7 ms | 16 ms |
| Taking a new schema in the place of this one, once | 4.2 ms | 4.2 ms | 16 ms |

Not checked: the steps above by a person (a script did them in the installed program), other GraphQL servers, a screen reader, macOS and Windows.

## Known problems

- A schema with more than 500,000 types, fields, arguments and values isn't read. Vectra says so, and queries can still be written.
- The query has no colours, and nothing is suggested while typing.
- Arguments and variables aren't checked against the schema. Only fields and types are.
- A query with several operations can't be sent, because the one to run can't be chosen. Subscriptions aren't supported.
- A `{{variable}}` without quotes in the variables is reported as a mistake while editing. Sending fills it first.
- The method field can show something else than POST for a saved request. It is still sent with POST, as the line above the query says
  until there is a schema.
- The schema belongs to one tab and isn't kept when the tab closes. It isn't fetched again by itself.
- A search shows up to 2,000 matches.
- Arguments that are needed get an example value, such as `""` or `0`, to replace.

## Where it lives

- `vectra/graphql_schema.blood`: asks for a schema and reads it. `vectra/graphql_query.blood`: checks a query and puts fields in it.
- `vectra-app/graphql/graphql.blood`: the state. `view.blood`: what is drawn.
- `vectra-app/tabs/tabs.blood`: `fetch_schema`. `testserver/graphql.go`: the test API.
