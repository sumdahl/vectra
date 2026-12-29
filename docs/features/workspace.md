# Collections and environments in the window

Tickets: #34 and #40. Open a folder, and work with the collections in it.

## What it does

- **Open a folder** loads a workspace, or makes one. Vectra opens it again at the next start.
- The tree shows collections, folders and requests. Click a request to open it in a tab. A request that is already open is shown, not opened twice.
- "..." or a right click shows a row's actions: add a request or folder, rename, delete. Deleting asks first and says how many requests go.
- **Ctrl+S** saves the tab. A request that was never saved asks for a name and a folder. "•" on a tab means unsaved changes, and closing such a tab asks first.
- **Import** reads a Postman collection (v2.1) or environment, saves it, and lists what was left out.
- The menu beside the tabs picks the environment. A request uses its variables, those of the folders around it, and their auth.
- **Environments** in the rail lists the environments. A new or existing one opens as a table of variables, with a name, a value, "Secret" and a description.
- **Variables**, in a folder's or collection's actions, opens the same table and the authorization for requests that inherit it.
- Secret values are masked until "Show secret values", and are kept in a private file that Git ignores.
- Closing a changed table, or quitting with unsaved changes, asks first.
- The disk is used on its own thread, so the window doesn't wait. A problem appears under the tabs, and the tab keeps its changes.

## Test it by hand

Start with an empty folder. Run `cd testserver && go run .` in another terminal. `HTTP` is the `http` address that it prints.

| Step | Passes when |
|---|---|
| 1. Open a folder, make a collection "Shop", and add a request to it | Both appear in the tree, and as files in the folder |
| 2. Type `HTTP/get` in the request and press Ctrl+S | "•" becomes "×", and the file has the URL |
| 3. Press Ctrl+T, type `HTTP/ip`, press Ctrl+S and pick "Shop" | It appears under "Shop" |
| 4. Change a request and press Ctrl+W | It asks. Cancel keeps the tab and the change |
| 5. Import a collection exported from Postman | Its folders and requests appear. Anything unsupported is listed |
| 6. Import a Postman environment, pick it, and send a request that uses `{{a variable}}` from it | The value is used |
| 7. Pick "No environment" and send it again | Nothing is sent, and the missing variable is named |
| 8. Open a request, change its file in another editor, then change it in Vectra and press Ctrl+S | A problem is shown, and the other change is still in the file |
| 9. Delete a folder | It asks, and says how many requests it holds |
| 10. Close Vectra and start it again | The same workspace is open |
| 11. Under Environments, make "Local" with `host` set to the server's address, and save | It appears in the list and in the menu beside the tabs |
| 12. Pick it, and send `{{host}}/get` | `200 OK` |
| 13. Add a variable `token`, tick Secret, save, and run `grep -r` for its value in the workspace folder | Only a file in `.vectra` has it, and `git status` doesn't list that file |
| 14. In "Shop", open Variables, choose Bearer token, save, and send `{{host}}/bearer` from a request that inherits | `200 OK` |
| 15. Change a variable and close the window without saving | It asks. Cancel keeps the change |

## Known problems

- Tabs aren't opened again at the next start.
- There are no global variables, and nothing shows which value of a variable wins.
- Making a saved value secret doesn't remove it from Git's history.
- An environment can't be saved while another save is running. Vectra says so, and keeps the changes.
- A save that fails while Vectra is closing isn't reported.
- Folders are typed as a path, because Blood has no file dialog on Linux.
- Requests can't be moved, duplicated or searched, and deleting has no Undo.
- After a change by another program, opening the workspace again shows its version. There is no comparison yet.
- The sidebar is hidden in a window narrower than 900 points.
- After another workspace is opened, tabs of the old one stay open as requests that were never saved.
- The tree draws every open row. Collections with more than about 1,000 visible requests haven't been measured.

## Where it lives

`vectra-app/library/`: `tree` (the data), `library` (the state), `actions` (what clicks do), `keeper` (the disk thread), `settings` (variables and auth) and the views.
