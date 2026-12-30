# Variables

Fills `{{name}}` in a request from five scopes, and reports each name it can't fill. Issue: #15.

In the address, a variable is blue when it has a value and red when it has none (Issue: #145). Move the pointer over the address to see each value and where it comes from.
A variable of a collection works without an environment. The closest place wins: script, data file, environment, folder, collection, then globals.

## Try it

| Step | Passes when |
|---|---|
| 1. Import a collection that has its own `baseUrl`, and open a request | `{{baseUrl}}` is blue with "No environment" |
| 2. Move the pointer over the address | A card shows the value and "Collection:" with its name |
| 3. Make an environment with another `baseUrl`, and pick it | The card shows that value and "Environment:" with its name |
| 4. Type `{{nothing}}` in the address | It is red, and the card says that it has no value |
| 5. Use a variable that is secret | The card says "a secret value", never the value |
| 6. Double-click a word in the address, a param or a header, then click three times | The word is selected, then everything in the field (Issue: #146) |

## Checked

- Automated tests: the order of the scopes, disabled and repeated names, the method, URL, headers and body, values inside
  values, cycles, unknown names, secrets, and values that grow or nest without end.
- Not tested: speed on large bodies.

## Known problems

- The card opens only with the pointer, not with the keyboard, a screen reader doesn't hear it, and it can't open the place where the value is.
- An address that may be longer than its field isn't coloured. The card works. While an input method composes text in a coloured address, that text can't be seen.
- Only the address is coloured, not the params, headers and other fields.
- A name can't be built from another variable: in `{{a{{b}}}}` only `{{b}}` is filled.
- Spaces count, as in Postman: `{{ host }}` isn't `{{host}}`.
- A body that isn't valid UTF-8 is binary, and its variables aren't filled.
- `has_secret` covers a whole text or request. `secrets` on the filled text or request has the names. It doesn't say which part holds one. To show a request, fill it with
  `secrets: .KeepName`, which leaves secret names in place of their values.
- Limits: 64 variables inside each other, and 16 MiB added to one request.

## Where it lives

`vectra/variables.blood`
