# gRPC

Lists and calls the methods of a gRPC server with [`vectra-cli`](cli.md). Messages are written and shown as JSON. Issues: #73, #77.

**The window can't call gRPC yet.**

## Try it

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

## How it works

- `http://` means no TLS, and `https://` means TLS. gRPC always uses HTTP/2.
- The schema comes from the server's reflection, version 1 or 1 alpha. For a server without it, use `--proto FILE`, or `--descriptors FILE` with what
  `protoc --include_imports --descriptor_set_out=FILE` wrote. Imports start in `--proto-root`, usually the folder of the file, and can't leave it.
- `--metadata NAME=VALUE` is sent with the call, and also with the question for the schema. The value of a name that ends in `-bin` has to be base64.
- JSON follows protobuf's own rules: 64-bit numbers and bytes are text, enums are names, and times look like `"2026-01-31T10:00:00Z"`.
- Exit codes: 0 when the status is `OK`, 3 for any other status, 1 when there was no gRPC answer or the call isn't possible.
- An AI agent has the tool `grpc`, over [`mcp` and `ask`](cli.md). It lists methods, gives an example of a message and calls a method. It needs `--allow-send`,
  also for the list, follows `--allow-host`, always checks certificates, and can't name a file. Secret values of the workspace are hidden in what it gets.
- `--json` prints the status, metadata, trailers, and each message as JSON text.

## Checked

On Linux, against gRPC's own Go server and its test service: reflection, one message and streams in each direction, metadata, an answer of 3 MB, failures with
their messages, a time limit, an untrusted certificate, a server without HTTP/2, and all three sources of a schema. An agent's list, example, call, long answer in parts, refused send,
refused host and forged `Host` header. The bytes and JSON of 6 messages with every kind of
field are the same as with Google's Go library. 5,000 random messages and schemas only give errors.

**Not checked:** the steps above by hand, macOS, Windows, servers in other languages, a certificate from a public authority, and schemas of real companies.

## Known problems

- All messages of a stream are sent at once, and the answers are shown when the server ends the call. A call that never ends gives only a timeout.
- `--proto` reads proto3 only, and refuses some valid files. `--descriptors` and reflection also take proto2, but without its groups and extensions, and without
  checking required fields. Editions are read as proto3.
- Fields that the schema doesn't know are left out without a word.
- Compressed messages are an error. Vectra never says that it accepts them.
- Metadata can be seen in the list of running programs, like other arguments.

## Where it lives

- `vectra/grpc/schema.blood`: reads the types. `reflection.blood` and `proto_files.blood`: where they come from
- `vectra/grpc/to_json.blood`, `from_json.blood` and `example.blood`: messages
- `vectra/grpc/call.blood`: one call. `vectra-cli/grpc.blood`: the command
