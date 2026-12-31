# Globals, history and unsaved work

Global variables, a history that survives a restart, and unsaved tabs, variables and folder scripts that come back after a crash. Issues: #59, #103.

## Try it

Start the [test server](../../testserver/README.md). Build Vectra with `blood build vectra_app.main --release -o build/vectra`, start `build/vectra`, and open a folder. `HTTP` is the server's `http` address.

| Step | What you should see |
|---|---|
| 1. **Environments**, **Globals**: add `host` with the address behind `http://` in `HTTP`, and `token` with `abc123`, marked Secret. Save | `globals.toml` in the folder has `host` and `token`, but not `abc123` |
| 2. In a new tab, send `http://{{host}}/anything/{{token}}` | `200 OK`, and the answer has `abc123` |
| 3. Make an environment where `host` is `nowhere.test`, pick it, and send again | It can't find `nowhere.test`: the environment wins |
| 4. Import Postman's exported globals | They join yours. Yours stay when a name is there already, and that is listed |
| 5. `vectra-cli list FOLDER` | A line `globals: host, token (secret)` |
| 6. Open **History** | The sends of today, with their times and `200`. The one to `nowhere.test` says `failed`. The URL has `{{token}}`, not `abc123` |
| 6a. Type `failed` in the search, then `get 200`, then press Escape | Only the entries with all of the words, in any order. Escape shows all again |
| 6b. Point at an entry: its time appears. Press the cross beside it | Only that one is gone, also after a restart |
| 7. Send `http://me:pw@{{host}}/get?api_key=1&page=2` | History has it without `me:pw@` and without the `1` |
| 8. Close Vectra and start it | The same history |
| 9. Press **Turn off**, send something, and restart | Nothing was added, and it is still off |
| 10. Press **Clear** and confirm | The list is empty, and `history.json` is gone |
| 11. Type a URL in a new tab, change a saved request without saving, wait two seconds, and run `pkill -9 -x vectra`. This ends every Vectra window | Vectra is gone |
| 12. Start it | "2 unsaved tabs are back". The saved request is still linked to its place, with a dot |
| 13. Quit without saving, and start it again | No tabs come back, and `unsaved` has no `.json` file |
| 14. Write a script in a new tab, wait, kill Vectra, start it, and press Send | It asks before the script runs |
| 15. Press **…** beside a folder in a collection, then **Settings** and **Scripts**. Write a script and a secret variable, don't save, wait two seconds, kill Vectra, and start it | The folder's screen is open with both. "The changes to … are back". Its scripts say that they aren't trusted |
| 16. Do the same, but change `name` in that folder's `folder.toml` before the start | The screen doesn't open, and Vectra says that the changes wait. With the old name and another start, they are back |

The files are in Vectra's settings folder: `~/.config/vectra`, or `%APPDATA%\vectra` on Windows.

## Globals

They belong to the workspace and count after the environment, the folders and the collection. The file is `globals.toml`, and secret values are in
`.vectra/secrets.toml` as always. `vectra-cli send-saved` and `run` use them too, also for agents. They are the user's own values, so they may set a
host, but a variable that an agent gives can't change it.

What a script sets with `pm.globals.set` still isn't written down. Saving the globals brings the saved values back.

## What history keeps

The method, the URL as it was typed, the time, and how it went: the status, or `failed`, `cancelled` or `connected`. **Never a header, a body, a response or an authorization**, so a header typed by hand isn't in it.
From the URL it leaves out:

- a name and password before the host, unless they are only `{{names}}`
- the values of params that are called like a credential, such as `token`, `api_key`, `password`, `signature` or `session`
- everything after `#`, where some logins put tokens
- the saved secret values of the open workspace, which become `{{name}}`

Each send has a number, so that a result is never written on another one with the same URL. The same request sent twice in a row is listed once, with the result of the last one.
A send whose tab was closed before the answer has no result. Neither do entries from before this version.

It has the last 1,000 sends of the last 30 days, and no URL above 8 KB. All windows share it. A file that can't be read becomes `history.json.damaged`, and a new one starts.
When it can't be moved, nothing is written. **Clear** removes both.

**What it can miss:** a secret in the path, such as a webhook address, or in a param with a harmless name, when it isn't a secret variable.
Make it a secret variable, or turn history off. Turning it off keeps what is there. **Clear** removes that.

## What is kept of unsaved work

About a second after a change, all unsaved tabs, and the open screen of a folder, a collection, an environment or the globals, go to `unsaved/1.json`, on a thread of its own. **The file has everything that you typed, also passwords
and tokens, and it isn't encrypted.** Only your user can read it. It is removed once nothing is unsaved, and when you quit.

- Each window has its own file and a lock beside it. A new window takes over the files of windows that are gone, never those of an open one.
- A tab goes back to its saved request only if that request is still the same. Otherwise it comes back as a new one, so nothing is overwritten by accident.
- Recovered scripts aren't trusted. Vectra asks again, unless they are exactly those of a collection that is trusted.
- The screen of a folder, a collection, an environment or the globals opens again with its changes, also its secret values. If what it changes was changed meanwhile, Vectra says so
  before you save over it. If it is gone, or another workspace is open, the changes wait, also after you quit, and Vectra says so at each start.
- Hosts in recovered variables don't count as typed by you, so Vectra asks once before a secret goes there.
- At most 100 tabs with 4 MB of bodies and scripts are kept, for 90 days. Vectra says when one doesn't fit.
- A file that can't be read is renamed to `.damaged` and named. Vectra starts as usual.

A folder that holds Vectra's settings can't be opened as a workspace, because these files could then get into Git.

## Checked

Automated tests on Linux cover each point above except the limit of 16 windows. They use a file system in memory, and a real folder for the locks
and rights. The network tests use globals from a Postman file with the real `vectra-cli`.

The real program was started with files of two gone windows and a damaged one, killed with `SIGKILL` together with a second window, and started again.
Both tabs were still in its file each time. The pictures of the screens were looked at. That was before screens of variables and scripts were kept: those have only the automated tests.

`scripts/budgets.py unsaved` types in a 1 MB body while tabs are kept about every eighth key, and closes during a write.

Not checked: the steps above by a person, a loss of power, a real export of globals from Postman, a screen reader, macOS and Windows.

## Known problems

- The time of an entry in the history only shows under the pointer, and not for the keyboard.
- Up to about a second of typing is lost in a crash, and more while the disk is slow.
- Changes to a collection whose save failed don't come back, and neither do those on the screen of an example.
- After a crash of several windows, one screen comes back at each start. The others wait.
- Changes that wait for a folder that never comes back can't be dropped in the window. They end after 90 days, or when you delete the file.
- A `.damaged` file stays until you delete it, and it can have passwords.
- Signing out or shutting down can count as a crash. Then the tabs come back.
- On Windows, the files have the rights of their folder.
- More than 16 windows at once: the others can't keep their tabs, and say so.
- The limits of the history can't be changed. DESIGN.md asks for that.
- WebSocket connections are in the history as `GET`.
- Nothing shows which value of a variable wins.

## Where it lives

- Globals: `vectra/collections.blood`, `vectra/store/collections_files.blood`, `vectra-app/library/settings.blood`
- History: `vectra-app/history/`. `kept_url` decides what is left out
- Unsaved tabs and screens: `vectra-app/tabs/unsaved.blood`
- `vectra-app/library/keeper.blood` is the thread that uses the disk
