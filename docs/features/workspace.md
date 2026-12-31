# Collections and environments in the window

Tickets: #34, #40 and #46. Open a folder, and work with the collections in it.

## What it does

- **Open a folder** loads a workspace, or makes one. Vectra opens it again at the next start.
- On Linux, opening a folder, **Import** and **Export** open your desktop's own file dialog, through the XDG desktop portal (Issue: #138). What you pick there is
  used at once. After a cancel you can type the path instead, or press **Choose...** to open the dialog again. On macOS and Windows, and without a portal, the path is typed.
- The tree shows collections, folders and requests. Click a request to open it in a tab. A request that is already open is shown, not opened twice.
- "..." or a right click opens a menu over the page with a row's actions: add, run, rename, duplicate, move, export and delete, as far as they fit the row. The arrow keys move in it, and Escape or a click outside closes it.
- On a row with the focus, Ctrl+E renames, Ctrl+D duplicates and Delete deletes (Cmd on macOS). Deleting asks first and says how many requests go.
- The search field shows what matches by name, method or URL. The request of the active tab is marked.
- With a workspace of thousands of requests, only the rows in view are drawn. The wheel scrolls, and with the focus on a row, Up, Down, Page Up and Page Down move it. Tab goes only through
  the rows in view.
- **Duplicate** copies a request, folder or collection beside itself. **Move** puts one in another folder or collection. Between collections, the new
  place is saved before the old one, so a failure leaves two copies and never none.
- **Ctrl+S** saves the tab. A request that was never saved asks for a name and a folder. One from **+ Request** is in its folder at once, and asks for its name at the first save. "•" on a tab means unsaved changes, and closing such a tab asks first.
- **Import** reads a Postman collection (v2.1), environment or globals, saves it, and lists what was left out.
  A new or renamed collection is prepared in the private folder and moved to its place at once, so after a crash all of it is there or nothing. 5,000 requests took
  0.3 s on a laptop with btrfs, and 6 s before (Issue: #130). It took 4.5 s on GitHub's macOS computer and 35 to 54 s on its Windows computer.
  There, making sure of one file takes about 6 ms, and more threads only wait for each other. The virus scanner makes no difference. It is done once for each import, so there is no second, faster
  way with a journal, which could lose data. Windows can refuse the move while another program reads the new files. Then they are written one after another, and a crash can leave a part. The sidebar says "Importing..." and "Saving..." while it runs.
- The menu beside the tabs picks the environment, and Vectra remembers the choice for the last workspace, beside its settings and not in the workspace. A request uses its variables, those of the folders around it, and their auth.
- **Environments** in the rail lists the environments. A new or existing one opens as a table of variables, with a name, a value, "Secret" and a description.
- **Settings**, in a folder's or collection's actions, opens the same table, the authorization for requests that inherit it, and scripts. For a collection it also has client certificates.
- Secret values are masked until "Show secret values", and are kept in a private file that Git ignores.
- Closing a changed tab, table or example, or quitting with unsaved changes, offers to save first (Issue: #139). **Save and quit** saves everything that has a place, and
  asks for the name and folder of each request that has none. A cancel, or something that can't be saved, stops it, and Vectra stays open.
- Quitting waits for saves that are running. Quit again to stop waiting.
  If an import left something out meanwhile, or something failed, the window stays open and says so.
- **Closing without saving** goes back to what the disk holds. A save that is still running when a newer change is given up isn't undone.
- While a workspace opens, nothing in the sidebar can be changed. From 32 files on, a collection is read by several threads. With 1,000 requests of 6 KB on a laptop with btrfs, that took 75 ms
  instead of 138 ms after the files had left the memory, and as long as before (about 22 ms) when they were still in it. Problems are listed in the same order as with one thread.
- The disk is used on its own thread, so the window doesn't wait. A problem appears under the tabs, and the tab keeps its changes.

## Test it by hand

Start with an empty folder. Run `cd testserver && go run .` in another terminal. `HTTP` is the `http` address that it prints.

| Step | Passes when |
|---|---|
| 1. Open a folder, make a collection "Shop", and add a request to it | Both appear in the tree, and as files in the folder |
| 1a. On Linux, press **Folder** and **Import** | Your desktop's file dialog opens. A picked folder opens at once. After Cancel, the path can be typed |
| 1b. Change two saved requests and quit | "Save and quit" writes both and closes Vectra |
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
| 14. In "Shop", open Variables, choose Bearer token, write `{{token}}`, save, and send `{{host}}/bearer` from a request that inherits | `200 OK` |
| 15. Change a variable and close the window without saving | It asks. Cancel keeps the change |
| 16. Search for a part of a URL | Only what matches and its folders are shown. Escape clears it |
| 17. Move a request to another collection, then look in both folders on the disk | The file is only in the new one, and its tab still works |
| 18. Import a large collection and press Ctrl+Q at once | Vectra closes when it is saved. After a restart the collection is there |
| 19. Import a collection that uses Hawk auth and press Ctrl+Q at once | The window stays open and says what was left out. Ctrl+Q then closes it |
| 20. Save a request, change it again, and close the tab without saving | Opened again, it is as it was saved |

## Known problems

- The desktop's file dialog isn't attached to Vectra's window, and stays open when Vectra's own dialog is closed. What is picked then does nothing.
- Only unsaved tabs and screens are opened again, and only [after a crash](keep-work.md).
- Nothing shows which value of a variable wins.
- Making a saved value secret doesn't remove it from Git's history. The screen says so.
- An environment can't be saved while another save is running. Vectra says so, and keeps the changes.
- A save that fails after Vectra was told to stop waiting isn't reported.
- When a save fails after it wrote some of its files, quitting asks until a save succeeds, also when the change was taken back.
- Folders are typed as a path, because Blood has no file dialog on Linux.
- Deleting has no Undo, and nothing can be dragged.
- **A password or token typed in a collection's Authorization goes into a file that Git sees.** The screen says so. Use a secret variable.
- After a change by another program, opening the workspace again shows its version. There is no comparison yet.
- In a window narrower than 900 points, the sidebar and the request can't be seen at the same time.
- After another workspace is opened, tabs of the old one stay open as requests that were never saved.
- The tree draws every open row. Collections with more than about 1,000 visible requests haven't been measured.

## Where it lives

`vectra-app/library/`: `tree` (the data), `library` (the state), `actions` (what clicks do), `keeper` (the disk thread), `settings` (variables and auth) and the views.
