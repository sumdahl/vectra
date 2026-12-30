# Files in a body

Send files in form-data, or one file as the whole body, from the window and the command line. Issue: #58.

## Which files may be read

A path in a request says nothing about who wrote it: an imported collection or a cloned folder can name `~/.ssh/id_ed25519`. So Vectra asks.

- **In the window**, Send shows the real path of each file, with every link and `..` followed, its size, and the host that would get it. Nothing is
  sent to that host until you press "Allow and send".
- The answer counts for this collection, this host and this version of the file. After the file's size or time of change differs, Vectra asks again. It also asks again when the
  request stops checking the server's certificate.
  It is kept outside the workspace, in `trusted-scripts.json` beside the settings, so a folder can't bring its own answer. For a request that
  isn't saved, it counts until its tab closes.
- Files inside the workspace are asked about too, because a link in it can lead anywhere.
- **On the command line**, a file that you name in a cURL command that you type is allowed. A path in a saved request, a request file or
  standard input needs `--allow-file`.
- **An agent can't send any file**, also not with a saved request that you allowed in the window. See [Command line and AI agents](cli.md).

## Try it

Start the test server and Vectra as in [Sending](sending.md). `HTTP` is the `http` address it prints. Open a workspace folder, called `WORK`, and
put a small picture `a.png` in it.

| Step | What you should see |
|---|---|
| 1. Pick POST, type `HTTP/vectra/upload`, and pick Body, form-data | The table has a File box in each filled row |
| 2. Add the field `photo` with the full path of `a.png`, and tick File | A line below says how paths work |
| 3. Press Send | The real path, the size and the host. Nothing was sent |
| 4. Press "Allow and send" | `200`, with the name `a.png`, the type `image/png` and the right size |
| 5. Send it again | It is sent without a question |
| 6. Save the request in a collection | The path becomes `a.png`, and it can still be sent without a question |
| 7. Change the picture and send | It asks again, and says that the file changed |
| 8. Delete the picture and send | "A file can't be sent", because it doesn't exist |
| 9. Run `ln -s ~/.ssh/known_hosts WORK/cat.png`, and send `cat.png` | It shows the path in `.ssh`, not `cat.png`. Don't allow it |
| 10. Copy `WORK` to another folder, open that, and send | It asks again |
| 11. Pick binary, and type the path of a file of 100 MB | It is sent, and the window stays responsive |
| 12. Send that file to `HTTP/vectra/upload/stall`, and press Cancel | "Cancelled after ..." at once |
| 13. Send it to `HTTP/redirect-to?status_code=307&url=HTTP/vectra/upload` | The file arrives, although it was sent twice |
| 14. Paste `curl HTTP/vectra/upload -F 'f=@/full/path/a.png'` into the URL | It becomes a form with a file |
| 15. Run `vectra-cli send "curl HTTP/vectra/upload -T a.png"` | The size and hash of the file |
| 16. Run `vectra-cli send-saved WORK "COLLECTION/REQUEST"` | It names the file and `--allow-file`, and sends nothing |

It passes when every step matches.

## Checked

On Linux, against the Go test server, which reports the size and SHA-256 of what arrives:

- 100 MB with the real `vectra-cli`, as a binary body, in a form, and sent twice after a 307. Each arrived whole, and the program needed no more than
  30 MB above what a request without a file needs. The files are read on a worker thread, 256 KB at a time.
- Forms and binary bodies of 0 bytes, 1 byte and several pieces, over HTTP/1.1 and HTTP/2, also after a 307. A 302 becomes a GET without the file.
- A file that was allowed for one host isn't sent on to another by a redirect.
- Cancel takes less than 100 ms while an upload stands still, and a timeout then says "sending the body".
- Links to files and folders, `..`, `~`, folders, devices, missing files, a link in the place of an allowed file, and files that change between two pieces,
  also when their time is set back.
- What was allowed is remembered for its collection only, not for a copy, and moves along when a new request is saved.
- An agent with every permission, with files in its own requests, in saved ones and in a run. The answer is the same whether the file exists or not.
- The form, the binary body and the question were drawn with the real renderer in both themes and looked at.
- A memory checker found no error in the C code during uploads.

Not checked: the steps above by a person, macOS and Windows, a screen reader, a folder on a network, servers on the internet, and files above 100 MB.

## Known problems

- There is no file dialog, because Blood has none on Linux. The path is typed, and `{{variables}}` in it aren't filled.
- The time limit covers the whole upload, and is 30 seconds unless the Settings tab says otherwise. There is no progress bar.
- After an upload, a server that redirects to another host makes Vectra ask, and allowing it sends the request to the first server again.
- When a script changes the host, or sets a variable that was missing, the question comes after the scripts before sending ran. They run again then.
- A file that changes during an upload stops it, and the server has a part of it. Vectra compares its size, times and identity, not its content.
- On a network folder that doesn't answer, Cancel shows at once, but the worker stays busy until the system gives up.
- The type comes from the end of the file's name, for about ten common types. Otherwise it is `application/octet-stream`. A field with its own type
  can't be edited in the window. It is sent and kept as it was saved.
- A form with files can't be turned into a cURL command yet. A binary body can.
- Pasted `-F 'f=<file'`, `--data-urlencode name@file`, `-H @file`, cookie files, and several files joined by `-d` aren't sent. Vectra says which
  option it was. `-d @file` is sent with its line breaks, which cURL would remove.
- What was allowed can only be taken back by deleting `trusted-scripts.json`, which also ends the trust in scripts.
- Scripts see the text of a form without its files. One that replaces the body removes the files.

## Where it lives

- `vectra/body_files.blood`: files in a request, and who may read them. `vectra/prepare_request.blood` and `multipart.blood` place them in the body.
- `vectra/curl/upload.blood`: checks the files and reads the pieces. `transport.blood` gives them to libcurl.
- `vectra-app/scripts/trust.blood`: the question and the list. `vectra-app/table/` and `vectra-app/editor/`: typing a path.
- `vectra-cli/print.blood`: `--allow-file`.
