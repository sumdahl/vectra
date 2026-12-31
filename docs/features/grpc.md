# gRPC

Lists and calls the methods of a gRPC server, in the window and with [`vectra-cli`](cli.md). Messages are written and shown as JSON.
Issues: #73, #77, #92, #101.

## Try it in the window

Start the test server and Vectra as in [Sending](sending.md). `GRPC` and `GRPCS` are the `grpc` and `grpcs` addresses it prints.

| Step | What you should see |
|---|---|
| 1. Press Ctrl+T, open the menu of methods beside the URL, and pick gRPC | The sections Message, Metadata, Authorization and Settings |
| 2. Type `GRPC` as the URL, and press Fetch methods | A list of services with their methods |
| 3. Search for `unary`, and press `UnaryCall` with the pointer | The method is filled in, and an example with every field is in the message |
| 4. Make the message `{"responseSize": 3}`, and press Ctrl+Enter | `0 OK`, the time, and one message with the body `AAAA`. Metadata has the headers and trailers |
| 5. Pick `StreamingOutputCall` | It asks before it replaces your message. "Keep mine" keeps it |
| 6. Send `{"responseParameters": [{"size": 1}, {"size": 2}]}` | Two messages, the newest first. Picking one shows all of it |
| 7. Send `[{"payload": {"body": "AAAA"}}, {}]` to `StreamingInputCall`, and press Finish sending | `"aggregatedPayloadSize": 3` |
| 8. Send `[{"responseParameters": [{"size": 1}]}, {"responseParameters": [{"size": 2}]}]` to `FullDuplexCall` | Two messages in and two out. The call goes on until you press Finish sending |
| 9. Send `{"responseStatus": {"code": 5, "message": "gone"}}` to `UnaryCall` | `5 NOT_FOUND`, and "gone" |
| 10. Send `{"responseSize": "x"}` to `UnaryCall` | It names the field and says what it has to be. Nothing is sent |
| 11. Send `{"responseParameters": [{"size": 1, "intervalUs": 60000000}]}` to `StreamingOutputCall`, and press Cancel | "Cancelled after ..." at once |
| 12. Add the metadata `x-grpc-test-echo-initial` with `{{who}}`, set `who` in an environment, and call `UnaryCall` with `{}` | The value comes back in Metadata |
| 13. Change the URL to `GRPCS` and send | The certificate isn't trusted. It works after you turn "Verify the server's certificate" off in Settings |
| 14. Pick ".proto file", type the full path of a file, and press Fetch methods | It shows the real path and asks before it reads the file, and again for the files that it imports |
| 15. Save the request in a collection, quit Vectra, and open the request again | Everything is the same. In the collection's folder there is a readable file |
| 16. Run `vectra-cli send-saved WORK "COLLECTION/REQUEST"` | It says that this is a gRPC request, and sends nothing |
| 17. Do steps 1 to 6 with only the keyboard: Tab, Enter, and the arrow keys in both lists | Everything can be reached |
| 18. Send `{"responseParameters": [{"size": 1}, {"size": 2, "intervalUs": 5000000}]}` to `StreamingOutputCall` | The first answer at once, and the second after 5 seconds |
| 19. Send `{"responseParameters": [{"size": 1}]}` to `FullDuplexCall`, change the size, and press Send message or Ctrl+Enter | One more answer each time |
| 20. Press Send message with `{"nope": 1}` | It says why it wasn't sent. The call goes on |
| 21. Press Finish sending | `0 OK`. The messages stay |
| 22. Do step 18 with a timeout of 1000 ms in Settings, and then without one and press Cancel after the first answer | Both times the first answer stays |

## Try it on the command line

Start the [test server](../../testserver/README.md). `GRPC` below is its `grpc` address, and `T` is `grpc.testing.TestService`.

| Step | You should see |
|---|---|
| 1. `vectra-cli grpc GRPC` | Its methods with their types. `stream` marks those with more than one message |
| 2. `vectra-cli grpc GRPC T/UnaryCall --example` | JSON with every field, to fill in |
| 3. `vectra-cli grpc GRPC T/UnaryCall --data '{"responseSize": 3}'` | A payload with the body `AAAA`, and `OK` with the time |
| 4. `vectra-cli grpc GRPC T/StreamingOutputCall --data '{"responseParameters": [{"size": 1}, {"size": 2}]}'` | Two messages |
| 5. `vectra-cli grpc GRPC T/StreamingInputCall --data '[{"payload": {"body": "AAAA"}}, {}]'` | `"aggregatedPayloadSize": 3` |
| 6. `vectra-cli grpc GRPC T/UnaryCall --data '{"responseStatus": {"code": 5, "message": "gone"}}'; echo $?` | `NOT_FOUND: gone`, and 3 |
| 7. `vectra-cli grpc GRPC T/UnaryCall --data '{"responseSize": "x"}'` | It names the field and says what it has to be. Nothing is sent |
| 8. `vectra-cli grpc GRPCS`, with the `grpcs` address | The certificate isn't trusted. With `--insecure`, the methods are listed |
| 9. Connect an agent with `--allow-send` and ask it which methods `GRPC` has, and to call one | It uses `grpc`, and gives the right answer |

## How it works in the window

- **A gRPC tab** is a tab where gRPC is picked in the menu of methods. The body, params and scripts of an HTTP request aren't lost: they come back
  when you pick another method, until the tab closes.
- `{{variables}}` count in the server, the method, the metadata and the message. The metadata also gets the authorization of the request or its
  folder. Paths of files are taken as they are written.
- A call needs no list of methods. Without one, Vectra reads the schema of that service first.
- An example goes into the message only when the message is empty or is still the example before it. Otherwise Vectra asks. Ctrl+Z takes it back.
- For a method that takes many messages, the call stays open until you press Finish sending. The first message, or an array of them, goes out with Send.
  After that, Send message sends what is in the editor, with its variables. Each one that goes out is in the list too, with `{{name}}` instead of a secret value.
- **The timeout** counts for the whole call when you send one message. When you can send more, it counts only for connecting, because you need time to write. The
  server isn't told a limit then.
- Answers are shown when they arrive, and stay after Cancel, a timeout or an error. The limits for memory are those of [event streams](events.md).
- **Files** follow the rules of [files in a body](body-files.md): Vectra asks for each collection, server and version of a file. An import can't
  leave the folder where imports start. An import through a link is shown with its real path in the question.
- The network, files and conversion are on 8 threads of their own. The schema stays there too, because it can be large.
- The history keeps the server and the method, but no message.
- **Scripts** of the request and its collection don't run for gRPC.

### The file of a saved request

```toml
name = "Pay"
method = "GRPC"
url = "{{host}}"
headers = [
  { name = "x-shop", value = "42" },
]

[body]
type = "grpc"
method = "shop.v1.Orders/Pay"
message = '''
{
  "id": "{{order}}"
}'''
```

`url` is the server and `headers` is the metadata. Without more, the schema comes from the server. `proto = "api/shop.proto"` with an optional
`proto_root`, or `descriptors = "shop.binpb"`, name a file instead. All other requests are written as before.

An older Vectra doesn't know this type. It says that it can't load the file, leaves it as it is, and opens the rest of the collection.

`vectra-cli send`, `send-saved`, `run` and `to-curl`, the tools of an agent, and the runner refuse such a request with a message, before any script
or file of it is used. `list` names it.

## How it works everywhere

- `http://` means no TLS, and `https://` means TLS. gRPC always uses HTTP/2.
- The schema comes from the server's reflection, version 1 or 1 alpha. For a server without it, use `--proto FILE`, or `--descriptors FILE` with what
  `protoc --include_imports --descriptor_set_out=FILE` wrote. Imports start in `--proto-root`, usually the folder of the file, and can't leave it,
  also not through a symbolic link.
- `--metadata NAME=VALUE` is sent with the call, and also with the question for the schema. The value of a name that ends in `-bin` has to be base64.
- JSON follows protobuf's own rules: 64-bit numbers and bytes are text, enums are names, and times look like `"2026-01-31T10:00:00Z"`.
- A server is not trusted. Its schema can hold about 256 MB and 2,000 files, and all questions for it together may take as long as one call. An
  answer can have 100 MB, 1,000,000 messages, 100 levels and 256 MB of JSON. An example ends after about 200 KB. Google's own types are built in,
  so a server can't change them.
- Exit codes: 0 when the status is `OK`, 3 for any other status, 1 when there was no gRPC answer or the call isn't possible.
- An AI agent has the tool `grpc`, over [`mcp` and `ask`](cli.md). It lists methods, gives an example of a message and calls a method. It needs `--allow-send`,
  also for the list, follows `--allow-host`, always checks certificates, and can't name a file. Secret values of the workspace are hidden in what it gets.
  It gets the server's message only in `message`, and not also as `grpc-message` in the trailers.
- `--json` prints the status, metadata, trailers, and each message as JSON text.

## Checked

On Linux, against gRPC's own Go server and its test service: reflection, one message and streams in each direction, metadata, an answer of 3 MB, failures with
their messages, a time limit, an untrusted certificate, a server without HTTP/2, and all three sources of a schema. An agent's list, example, call, long answer in parts, refused send,
refused host and forged `Host` header. The bytes and JSON of 6 messages with every kind of
field are the same as with Google's Go library. 5,000 random messages and schemas only give errors.

In the window, on Linux, against the same Go server: the list, an example, all four kinds of method, metadata with a variable, a failure, an untrusted
certificate, messages one by one, a server that ends the call first, streams that are endless, cut or broken, and Cancel of a call that waits for a minute, with the next call answered in less than 200 ms. Files that weren't allowed, imports, an import that leaves the folder, and
files that were allowed for another server. With prepared answers: the search and picking by keyboard, wrong messages and addresses, a secret value in an
error, saving and a restart. Every command and the runner's code refuse a saved gRPC request and send nothing. The program from before this change was run on a workspace with
such a file: it listed the rest, named the file, and refused to send it. Its code for saving left the file as it was, also when a new request had the same name. Pictures in both themes and in a narrow window were looked at.

By a second agent, once and not in the automated tests: 6,000 random messages of a proto3 and a proto2 schema with every kind of field gave the same
JSON as Google's Go library and went back to the same message. Of 20,000 damaged messages, all that both could read gave the same JSON. 37,000 pieces of JSON,
right and wrong, gave the same value or an error in both, except as listed below. Servers with hostile schemas and answers were called, up to 90 MB.

**Not checked:** the steps above by a person (a script did them in the installed program), a screen reader, descriptor sets in the window, macOS, Windows, servers in other languages, a certificate from a public authority, and schemas of real companies.

## Known problems

- On the command line and for an agent, messages can't be sent one by one, and answers are shown at the end. They stop after a number of messages (`--count`, usually
  1,000, and 100 for an agent) or at the time limit, and give what arrived.
- 8 calls can run at once in the window. With 8 open streams, the next call waits, and says so.
- Of a long answer, the window keeps the newest 10,000 messages or about 32 MB, and says how many it dropped.
- One message of 100 MB stops the window once for about 0.1 s when it arrives, and one of 10 MB for 6 ms.
- The runner can't send gRPC requests, and there are no tests for them.
- A `.proto` file that imports files that import others makes Vectra ask once for each level.
- A message that doesn't fit the type that the schema gives is shown as bytes.
- The schema of a closed tab stays in memory until the next call.
- `--proto` reads proto3 only, and refuses some valid files. `--descriptors` and reflection also take proto2, but without its groups and extensions, and without
  checking required fields. Editions are read as proto3.
- Fields that the schema doesn't know are left out without a word. So are fields that were sent as another kind of value.
- A number that an enum doesn't have is shown as a number, also in proto2, where Google's library leaves it out.
- A little JSON is read that protobuf refuses, such as `"+1"` and `"01"` for a number, `null` in some lists, any text as a `FieldMask`, and
  base64 with only a part of its `=`. For a duration, `".5s"` and `"1.s"` are refused.
- An `Any` with a type that the schema doesn't have shows its bytes as base64 in `value`.
- One message, and the list of its numbers with a key for each, can't be larger than 64 MB and 1,000,000 fields.
- Compressed messages are an error. Vectra never says that it accepts them.
- Metadata can be seen in the list of running programs, like other arguments.

## Where it lives

- `vectra/grpc/schema.blood`: reads the types. `reflection.blood` and `proto_files.blood`: where they come from
- `vectra/grpc/to_json.blood`, `from_json.blood` and `example.blood`: messages
- `vectra/grpc/messages.blood`: the messages that a caller writes
- `vectra-app/grpc/caller.blood`: the threads. `grpc_editor.blood`: the method and the message. `call_session.blood`: the call and its answer
- `vectra/saved_request.blood`: `Body.Grpc`. `vectra/prepare_request.blood`: `prepare_call`
- `vectra/grpc/call.blood`: one call. `vectra-cli/grpc.blood`: the command
