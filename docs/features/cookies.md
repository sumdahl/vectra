# Cookies

Cookies that a server sets are sent with the next request to the same site. The window keeps them. On the command line only a collection run does, and only when you
ask. Each workspace has its own. Issues: #71, #56, #136.

## Try it in the window

Start the [test server](../../testserver/README.md) and Vectra. `HTTP` is the server's `http` address.

| Step | What you should see |
|---|---|
| 1. Send `HTTP/cookies/set?login=yes`, then `HTTP/cookies` | The second answer has `login` with `yes` |
| 2. Press **Cookies** beside Send | `login` below the server's address, with a hidden value |
| 3. Press **Show values**, close the dialog, and open it again | `yes`, and then it is hidden again |
| 4. In **Settings**, turn off **Send and keep cookies**, and send `HTTP/cookies` | No cookies in the answer |
| 5. Turn it on. Add the header `Cookie` with `mine=1`, and send | Only `mine` |
| 6. Remove the header. In **Cookies**, press **Delete** beside `login`, and send | No cookies |
| 7. Send `HTTP/response-headers?Set-Cookie=keep%3D1%3B%20Path%3D%2F%3B%20Max-Age%3D86400`, close Vectra, start it, and open **Cookies** | `keep` is there, until tomorrow |
| 8. Press **Delete all** | "There are no cookies." |
| 9. Do step 7 again, close Vectra, write `{` into the newest file in `~/.config/vectra/cookies`, and start it | It says that the saved cookies couldn't be read |

Then with two workspaces, `A` and `B`, that are folders of your own:

| Step | What you should see |
|---|---|
| 1. Open `A`, send the URL of step 7, and open **Cookies** | "Of the workspace" with the path of `A`, and `keep` |
| 2. Open `B`, and press **Cookies** in a new tab | The path of `B`, and "There are no cookies." |
| 3. In `B`, send `HTTP/cookies` | No cookies in the answer |
| 4. Close Vectra, copy `A` to `C`, start it, and open `C` | No cookies, and no message |
| 5. Close Vectra, rename `A` to `D`, start it, and open `D` | "This folder starts without cookies", with the old path |
| 6. Press **Cookies**, and **Use them here** | `keep` |
| 7. Close Vectra, start it, and open `D` | `keep`, and no message |
| 8. Close Vectra, write `{}` into `~/.config/vectra/cookies.json`, and start it twice | "You may have to log in again", only the first time. The file is gone |

## Try it on the command line

| Step | What you should see |
|---|---|
| 1. Make a collection whose first request logs in and gets a cookie, and whose second needs that cookie | |
| 2. `vectra-cli run FOLDER Collection` | The second request isn't logged in |
| 3. Add `--cookies` | It is |
| 4. Set `cookies = false` under `[settings]` in the second request's file, and run again | It isn't logged in |

It passes when every step matches.

## Rules

- RFC 6265 decides which cookie goes where: domain, path, Secure, expiry, and the prefixes `__Host-` and `__Secure-`.
- A cookie for a whole public suffix, such as `co.uk` or `github.io`, is refused. The list from publicsuffix.org is built in. It is from 2026-12-23, under the Mozilla
  Public License 2.0.
- Each redirect is looked at again, so a cookie never follows one to another site.
- A `Cookie` header that you write yourself is sent instead of the kept cookies.

## Where they are kept

The window keeps cookies that have an end date in the folder `cookies` in Vectra's settings folder (`~/.config/vectra` on Linux), in one file for each workspace. Only the user can
read them, and each is replaced in one step. They aren't encrypted. Cookies without an end date are only in memory, until Vectra closes.

## Whose cookies they are

Each workspace has its own cookies and [OAuth tokens](oauth.md), and requests without a workspace have theirs. So a collection from somebody else can't use your login at a site.

- **A workspace is its place on the disk:** the folder's real path, and the number that the disk gave the folder. Nothing in the folder says whose cookies it gets, so no file in it can claim
  those of another one. A copy is another workspace, and so is a new folder at an old path.
- **A folder that you moved starts without cookies**, because a stranger's folder would look the same. Vectra says so once, and **Cookies** offers those of folders that are gone. Only press
  **Use them here** when it is the same folder. Cookies without an end date and tokens don't move.
- **A request keeps its workspace** from when it is sent. A send, run, load test, WebSocket, gRPC call, MCP session or login that still runs when you open another workspace belongs to the old one.
- **A tab keeps it too**, when its request came from a workspace, the history or unsaved tabs. Saving it in the open workspace gives it to that one. What you type in a new tab uses the open
  workspace. A request that the assistant wrote counts as one without a workspace until you save it.
- **The command line and the MCP server** do the same with the folder that they are given. A request that is written as text, and not saved, has no workspace.
- **Cookies from before this** were in one file for all. Nobody can tell whose they are, so Vectra deletes them and says so once.

The jars are in memory, and the requests of a workspace that run at the same time share one. The disk is used on a thread of its own, after a send and after a change in the dialog.

## Checked

Unit tests: about 90 cases for where a cookie goes, public suffixes, URLs written to confuse, the prefixes, dates and limits. Network tests: a login that redirects, another host, and
turning it off. `scripts/test_run.py` does it with the real program. In the window, tests cover the dialog, the file, a new start, a damaged file, a disk that refuses, and a login on the test server with and without scripts.
For workspaces, tests cover two folders, a copied, moved and replaced one, tabs and the history after another one opens, an answer that comes after that, tokens, saved requests and runs of the command line, and the old file.
Not checked: the steps in the window by a person, a real site, a screen reader, macOS and Windows.

## Known problems

- On the command line, cookies are forgotten when the run ends, and can't be listed.
- The window can't add or change a cookie. The dialog lists 200 of them, and cuts long names and values.
- Some disks, such as FAT and network disks, can give a folder a new number each time they are connected. Then its cookies are offered again instead of used.
- A disk can give the number of a deleted folder to a new one. A folder that is made at the same path right after that can then count as the same one. Where a disk gives no number, only the path counts.
- Two Vectra windows each have their own jars. With the same workspace, the one that saves last decides what is in its file.
- On Windows, the file has the rights of its folder.
- A URL with a user name, or a host outside ASCII such as `shöp.com`, gets no cookies. Write such a host as `xn--...`.
- A Secure cookie isn't sent to `http://localhost`. Some browsers do that.
- SameSite is ignored, and WebSocket connections and scripts (`pm.cookies`) don't use cookies.
- The list of public suffixes only changes with a new version of Vectra.

## Where it lives

`vectra/cookie_jar.blood` has the rules, `vectra/cookies.blood` keeps a jar for each workspace, `vectra/workspace_id.blood` says what a workspace is, and `vectra/curl/transport.blood` uses it.
`vectra-app/library/cookies.blood` has the files and the dialog.
