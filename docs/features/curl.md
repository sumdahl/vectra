# cURL import and export

Turns a cURL command into a request, and a request into a cURL command. The command is only read, never run. Issue: #15.

## Try it

There is nothing to see yet. Run `blood test vectra/curl_command_tests.blood`: every test passes.

## Checked

- Automated tests: commands in the style of Chrome, Firefox and Postman, each kind of quoting, forms, encoded data, short
  options, files, unknown options, hostile input, and a property test that 2,000 random requests survive export and import.
- By hand, on Linux: bash and cURL 8.23 ran one exported command with quotes, `$`, backticks, brackets and binary bytes. A
  local server received the same method, URL, headers and body.
- Not tested: commands freshly copied from each program. The samples were written by hand in their style.

## Known problems

- "Copy as cURL (cmd)" from Windows is refused with its own error. "Copy as cURL (bash)" works.
- A URL without quotes ends at its first `&`, as in a shell. The rest is reported.
- `--location` is reported, because Vectra doesn't follow redirects yet. Postman adds it to most commands.
- Only the first request is read when a command has several URLs or `--next`.
- cURL's URL patterns, such as `[1-3]`, are kept as plain text without a report.
- `-u name` without a password is reported and not used. cURL would ask for the password.
- The value of an unknown option is taken for an argument, because nothing says where it ends. Both are reported.
- A header value made only of spaces is read back as a removed header. A request with a zero byte can't be exported.
- Export writes values in full. To share a command, fill the request with `secrets: .KeepName` first.

## Where it lives

`vectra/curl_command.blood` reads and writes commands, `vectra/shell_words.blood` handles quoting, `vectra/curl_options.blood`
lists cURL's options, and `vectra/multipart.blood` writes form bodies.
