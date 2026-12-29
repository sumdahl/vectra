# Variables

Fills `{{name}}` in a request from five scopes, and reports each name it can't fill. Issue: #15.

## Try it

There is nothing to see yet. Run `blood test vectra/variables_tests.blood`: every test passes.

## Checked

- Automated tests: the order of the scopes, disabled and repeated names, the method, URL, headers and body, values inside
  values, cycles, unknown names, secrets, and values that grow or nest without end.
- Not tested: speed on large bodies.

## Known problems

- Postman's dynamic variables, such as `{{$guid}}` and `{{$timestamp}}`, are reported as unknown.
- A name can't be built from another variable: in `{{a{{b}}}}` only `{{b}}` is filled.
- Spaces count, as in Postman: `{{ host }}` isn't `{{host}}`.
- A body that isn't valid UTF-8 is binary, and its variables aren't filled.
- `has_secret` covers a whole text or request. `secrets` on the filled text or request has the names. It doesn't say which part holds one. To show a request, fill it with
  `secrets: .KeepName`, which leaves secret names in place of their values.
- Limits: 64 variables inside each other, and 16 MiB added to one request.

## Where it lives

`vectra/variables.blood`
