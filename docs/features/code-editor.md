# Code editor

Edits request bodies, [GraphQL](graphql.md) and [scripts](scripts.md): typing, selection, the clipboard, undo, JSON colours, mistakes and formatting.
It shares its rows, caret and colours with the [response viewer](viewer.md). Issue: #29.

## Try it

The raw body in the [request editor](request-editor.md) uses it. To try it with a file, run `blood run vectra_app.code_editor.program.main -- file.json`, or without a file for an
empty JSON text. The program never saves, and prints the text when it closes. Ctrl is Cmd on macOS.

| Step | What you should see |
|---|---|
| 1. Type `{"a": [1, true, "x"]}` | Each kind of value has its colour. A line below names the mistake until the text is complete |
| 2. Press Shift+Alt+F, or the Format button | The JSON is laid out on several lines. The caret stays at the same letter |
| 3. Press Ctrl+Z, then Ctrl+Y | The old layout, and the new one again |
| 4. Press End, Enter | The new line starts with the same spaces as the one above |
| 5. Select two lines with Shift+Down. Press Tab, then Shift+Tab | Both move in, and out again |
| 6. Press Ctrl+Left and Ctrl+Right, also with Shift (Option on macOS) | The caret moves, or selects, word by word |
| 7. Select a word with two clicks. Press Ctrl+X, then Ctrl+V twice | The word disappears, and appears twice |
| 8. Press Ctrl+J twice, then Ctrl+N | The colours go and come back, and the text becomes empty |
| 9. Press Escape, then Tab | "Press Tab to leave the editor", and then the Format button has the focus |

## Checked

Automated tests on Linux, through the real `draw` and `update` without a window:

- Every key of the steps above, selecting with the mouse, and what an input method composes.
- 200 random changes, undone one by one, give back the first text, and redone, the last one. This runs with several seeds.
- A cut keeps the text when the system refuses it. The system's clipboard itself isn't tested.
- Format changes only white space, as the viewer's tests show. It does nothing to a text with a mistake.
- Ctrl+Enter still reaches the window while there is a mistake, so sending is never blocked.
- `./scripts/screens.sh` draws the editor in both themes. The pictures were looked at.

`./scripts/budgets.py editor`, on the maintainer's laptop, 2026-12-29, from the key to the drawn frame, 240 keys each:

| 1 MB of JSON | Middle | Worst | Limit for the middle |
|---|---|---|---|
| On many lines | 6.7 ms | 13.7 ms | 16 ms |
| On one line | 8.5 ms | 11.8 ms | 16 ms |

Not checked: the steps above by hand, a real input method, a screen reader, macOS and Windows.

## Known problems

- Times vary: the first of seven measurements on one line gave 14.8 ms in the middle and 20.8 ms at worst, for a reason that isn't
  known. Drawing takes most of the time.
- After each change the whole text is laid out and checked again, so typing gets slower with size. Several megabytes will feel slow.
- Format doesn't work while a body has comments, because it would lose them.
- `{{variables}}` outside quotes are shown as a mistake in JSON.
- Only JSON has colours. There is no search or replace yet.
- Undo keeps the last 32 MB of changes.
- Pasting and typing at several places at once isn't possible.
- The problems of the viewer with some scripts, the clipboard's size and wrapping apply here too.

## Where it lives

- `vectra-app/code_editor/code_editor.blood`: the text, undo and the clipboard. `draw.blood`: the line below it.
- `vectra-app/viewer/pane.blood`: caret, selection and scrolling, shared with the viewer. `viewer/draw.blood`: `draw_area`.
- `vectra-app/code_editor/program.blood`: the program that opens a file.
- `scripts/budgets/editor.py` and `vectra-app/code_editor/budget_tests.blood`: the measurements.
