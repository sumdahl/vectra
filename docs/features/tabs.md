# Tabs, history and headers

Requests open in tabs, as in Postman. Each tab has its own URL, headers, send and response. A sidebar lists what was sent. Issue: #21.

## Try it

Start the test server and Vectra as in [Sending](sending.md). `HTTP` is the test server's address.

| Step | What you should see |
|---|---|
| 1. Press Ctrl+T twice (Cmd+T on macOS) | Three tabs, with the new one active |
| 2. Send `HTTP/vectra/stall/headers`, switch to another tab and send `HTTP/get` | The second tab shows `200 OK` while the first is still sending |
| 3. Press Ctrl+W on the tab that is sending | It closes at once and the program stays responsive |
| 4. Press Ctrl+Tab, Ctrl+Shift+Tab, Ctrl+1 and Ctrl+9 | Next, previous, first and last tab |
| 5. Click a tab with the middle mouse button | It closes |
| 6. Type in the URL | The tab's × becomes a dot, for unsaved changes |
| 7. Add the header `X-Test: 1` and send `HTTP/headers` | The response lists `X-Test`. An empty row appears below the one you typed in |
| 8. Untick the header and send again | `X-Test` is gone from the response |
| 9. With a header row focused, press Alt+Down or Alt+Up | The row moves |
| 10. Click a line in History | The method and URL open in a new tab |
| 11. Drag the edge of the sidebar, and the bar above the response | Both resize |
| 12. Press Ctrl+B | The sidebar hides, and shows again |
| 13. Open 20 tabs | A page of tabs, with buttons that say how many are hidden on each side |

It passes when every step matches and typing never lags.

## Checked

Automated tests on Linux: sends in two tabs each reach their own tab, closing a tab cancels its send, the shortcuts, dragging
both edges, an arrow key on an edge, header order and duplicates, and the page of tabs. Pictures at 1280, 900 and 640 wide, and with
20 tabs, were looked at.

Not checked: the steps above by hand, the middle mouse button and Alt with the arrows in any test, a screen reader, macOS and Windows.

## Known problems

- The method can't be changed yet, and there is no body, params or auth: #22.
- Nothing can be saved yet, so closing a tab loses its request without asking. History is lost when Vectra closes.
- History keeps the URL, including any key in its query. It is only in memory. It keeps no headers or bodies.
- Tabs can't be dragged into another order.
- Below 900 wide the sidebar is hidden and can't be opened.

## Where it lives

- `vectra-app/tabs/tabs.blood`: the tabs and their sends. `view.blood`: the tab bar and its shortcuts.
- `vectra-app/table/`: the key and value table. `vectra-app/history/`: the history. `vectra-app/inputs.blood`: the text field and tick box.
- `vectra-app/shell.blood`: the layout that joins them.
