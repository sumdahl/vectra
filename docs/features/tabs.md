# Tabs, history and headers

Requests open in tabs, as in Postman. Each tab has its own URL, headers, send and response. A sidebar lists what was sent. Issue: #21.
[Globals, history and unsaved tabs](keep-work.md) says what is written to the disk.

## Try it

Start the test server and Vectra as in [Sending](sending.md). `HTTP` is the test server's address.

| Step | What you should see |
|---|---|
| 1. Press Ctrl+T twice (Cmd+T on macOS) | Three tabs, with the new one active. Its URL has the focus, so you can type at once |
| 2. Send `HTTP/vectra/stall/headers`, switch to another tab and send `HTTP/get` | The second tab shows `200 OK` while the first is still sending |
| 3. Press Ctrl+W on the tab that is sending | It asks because the URL isn't saved, then closes at once. The program stays responsive |
| 4. Press Ctrl+Tab, Ctrl+Shift+Tab, Ctrl+1 and Ctrl+9 | Next, previous, first and last tab |
| 5. Press Ctrl+L | The whole URL is selected, so that typing replaces it |
| 6. Type in the URL | The tab's × becomes a dot, for unsaved changes |
| 7. Add the header `X-Test: 1` and send `HTTP/headers` | The response lists `X-Test`. An empty row appears below the one you typed in |
| 8. Untick the header and send again | `X-Test` is gone from the response |
| 9. With a header row focused, press Alt+Down or Alt+Up | The row moves |
| 10. Click a line in History | The method and URL open in a new tab |
| 11. Drag the edge of the sidebar, and the bar above the response | Both resize |
| 12. Press Ctrl+B | The sidebar hides, and shows again |
| 12a. Make the window narrower than 900, and press Collections | The sidebar covers the request. Picking something, or pressing Collections again, brings the request back |
| 13. Open 20 tabs | A page of tabs, with buttons that say how many are hidden on each side |

It passes when every step matches and typing never lags.

## Checked

Automated tests on Linux: sends in two tabs each reach their own tab, closing a tab cancels its send, the shortcuts, dragging
both edges, an arrow key on an edge, header order and duplicates, and the page of tabs. Pictures at 1280, 900 and 640 wide, and with
20 tabs, were looked at.

Not checked: the steps above by a person, the middle mouse button and Alt with the arrows in any test, a screen reader, macOS and Windows.

## Known problems

- Tabs can't be dragged into another order.
- A click with the middle mouse button doesn't close a tab, because Blood 0.0.26 doesn't tell a program about that button.
- After a dialog is cancelled, no control has the focus. Press Tab, or Ctrl+L for the URL.

## Where it lives

- `vectra-app/tabs/tabs.blood`: the tabs and their sends. `view.blood`: the tab bar and its shortcuts.
- `vectra-app/table/`: the key and value table. `vectra-app/history/`: the history. `vectra-app/inputs.blood`: the text field and tick box.
- `vectra-app/shell.blood`: the layout that joins them.
