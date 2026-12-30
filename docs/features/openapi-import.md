# OpenAPI import

Makes a collection from an OpenAPI 3 description, as JSON or YAML: a folder for each tag, and a request for each operation. Issue: #84.

## Try it

Get a description, such as the one of [GitHub](https://github.com/github/rest-api-description) or [Stripe](https://github.com/stripe/openapi).

| Step | What you should see |
|---|---|
| 1. `mkdir work`, then `vectra-cli import work api.github.com.json` | "Imported the collection GitHub v3 REST API" in less than a second |
| 2. In the window, open the folder `work` | The collection, with a folder for each tag |
| 3. Open **meta**, then **Get the zen of GitHub**, and send it | A short sentence |
| 4. Open **repos**, then **Get a repository** | `owner` and `repo` are in Params, with their descriptions |
| 5. Fill them in and send | The repository |
| 6. Open **issues**, then **Create an issue**, and its Body | JSON with example values |
| 7. Press **Import** in the sidebar and type the path of another description | The same, in the window |

It passes when every step matches.

## How it works

- `baseUrl` is a variable of the collection, with the first server's address. The other servers are listed as left out.
- Only parameters that are required are ticked. Values come from the description's examples and defaults.
- A body is JSON if the operation takes JSON, then a form, then anything else. It comes from the first example, or is made from the schema.
- Basic, bearer and API key auth become the auth of the collection or the request. OAuth 2 and OpenID become a bearer token. The secrets are empty variables: `token`,
  `apiKey`, or `username` and `password`.
- The answers of an operation become [examples](examples.md) of its request, one for each example in the description, or one made from the schema. `2XX` becomes 200 and `default` becomes 500.
  Fields that are only written aren't in an answer. Together, the answers of a file can have about 20 MB.
- The file isn't trusted. A `$ref` to another file or address is never opened, only listed. Files that repeat themselves without end are refused or cut short, also when they
  repeat only a long text. A collection gets at most about 60 MB of text.

## Checked

- Automated tests: parameters, bodies, `$ref`, `allOf`, types that contain themselves, JSON against YAML, every refusal, and hostile files.
- By hand: 18 hostile files, each with at most 6 GB of memory. The slowest took 1.3 s, and the most memory was 570 MB.
- By hand with the command line: GitHub's description (14.7 MB of JSON, 0.2 s) and Stripe's (6.6 MB of YAML, 0.1 s). All 1,307 and 612 operations are there,
  with the right method, and for GitHub also with the right path.
- `scripts/test_import.py` imports a description with the real program and sends its requests to a real server.
- **Not checked:** the steps above by a person (a script did them in the installed program), the imported requests of GitHub and Stripe, macOS and Windows.

## Known problems

- Swagger 2.0 is refused. Convert it to OpenAPI 3 first. A description in several files needs to be put in one first.
- Importing a newer version of a description makes a new collection. It doesn't update the old one.
- Tests, callbacks, webhooks and cookie parameters aren't imported. Callbacks, webhooks and cookies are listed.
- Only the first tag, the first auth and the first example of an operation are used. A server that belongs to one operation isn't used.
- An example over 100,000 bytes has no lines and spaces added.
- A description can have `{{name}}` in an address or a value. If you have a variable with this name, its value is sent there. For a secret one, Vectra
  [asks](secrets-and-hosts.md) first.
- An import can't be cancelled.
- XML bodies without an example are empty. A list in the query has one value.

## Where it lives

`vectra/import_file.blood` finds out what a file is. `vectra/openapi_import.blood` and `vectra/yaml_value.blood` read it.
