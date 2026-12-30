# Postman export

Writes a collection as a Postman v2.1 file, or an environment or the globals as Postman exports them, so that your work can always leave Vectra. Issue: #105.

## Try it

| Step | What you should see |
|---|---|
| 1. In the sidebar, open the **...** menu of a collection and press **Export** | It asks for a folder |
| 2. Type a folder and confirm | "Exported", with the path of a new `.postman_collection.json`, and a list of what isn't in it |
| 3. Do it again | A second file with a number. The first one is unchanged |
| 4. Open an environment with a secret variable, and press **Export** | The list names the variable. The file doesn't have its value |
| 5. Import both files in Postman | The same folders, requests, params, bodies, authorization and scripts |
| 6. Send one of them in Postman, after you typed the secret there | The same answer as in Vectra |
| 7. `vectra-cli export FOLDER "Shop" --output shop.json` | The same file. With `--environment`, the name is an environment. It never replaces a file |

It passes when every step matches. Step 5 matters most: nobody has tried it with Postman's own program yet.

## What is different in the file

- **Secret values are never in it:** secret variables, passwords and client secrets of digest and OAuth 2.0, and the secrets of AWS, JWT and OAuth 1.0.
- A password, token or API key of the older kinds of authorization **is** in it when it was typed in full, as it is in the collection's own file. The list says so.
- A [client certificate](client-certificates.md) is written at each request that goes to its host, without its password. One without such a request is listed.
- gRPC and WebSocket requests are left out, because the format can't hold them. So are time limits and HTTP versions other than 1.1 and 2.
- Params that were typed in the URL join the list of params. One without a `=`, such as `?flag`, stays like that in Postman, but Vectra sends `?flag=` after importing it again.
- What looks like a secret and was typed into a request, such as a `password` in its body, stays in the file. It is named after the export.
- [Examples](examples.md) are in it. The secrets that Vectra knows are looked for again, and what was replaced is listed. A body that isn't text can't be in the format, so it is listed and left out.
- Paths of files are written as they are.

## Checked

- 500 random collections are the same after an export and an import.
- Postman's own library, `postman-collection` 5.3.1, read an exported collection the same as its original. This was done once, and isn't a permanent test.
- `scripts/test_import.py` exports with the real program and imports the file again.
- **Not checked:** Postman's program, the steps by a person, macOS and Windows.
