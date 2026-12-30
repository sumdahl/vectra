# Response viewer

Shows a response body, read-only: formatted and coloured JSON, or the raw text, with line numbers, selection and copying. Search, images
and binary data are in [Response](response.md). A 10 MB
body opens and scrolls as fast as a small one. Issue: #7.

## Try it

Start the test server as in [Sending](sending.md), and run `blood run vectra_app.main`. `HTTP` is the server's address. To look at a
file instead, run `blood run vectra_app.viewer.program.main -- file.json`. Ctrl+T switches the theme there.

| Step | What you should see |
|---|---|
| 1. Send `HTTP/vectra/json?size=10485760` | Raw text at once, and formatted, coloured JSON a moment later |
| 2. Scroll with the wheel, then drag the scroll bar to the bottom | It follows without stutter, and stops at the last line |
| 3. Press Raw, then Pretty | The text as the server sent it, and the formatted one again |
| 4. Drag over some text and press Ctrl+C. Paste it elsewhere | The same text |
| 5. Click twice on a word, then three times | The word is selected, then its line |
| 6. Press Ctrl+Home, then Shift+Down three times | Three lines are selected, and the button says "Copy selection" |
| 7. Press Tab | The focus leaves the text |
| 8. Make the window narrower | Long lines wrap again. Each line keeps one number |

## Checked

Automated tests on Linux:

- Formatting changes only whitespace: random JSON with repeated keys, escapes and unusual numbers keeps every token, and the result
  equals the standard library's. Thirty kinds of broken JSON are refused, as the standard library refuses them.
- Invalid JSON shows the line, column and reason above the raw text.
- Random bytes don't crash it. Bytes that aren't UTF-8 show as `U+FFFD`, with a notice.
- Rows equal a slow layout that places one character at a time, for random text with tabs, marks and wide characters.
- Selecting and copying by mouse and by keyboard alone, Tab in and out, scrolling to both ends, and dragging the scroll bar.
- Characters that are invisible or reorder text are made visible, and are still copied exactly.
- A replaced body stops being prepared, and its parts are never shown. So does the body of a closed tab.
- Each tab shows its own body, also when the bodies are ready in another order.
- Every state was drawn in both themes with the real renderer and looked at: `./scripts/screens.sh`.

`./scripts/budgets.py viewer`, on the maintainer's laptop, 2026-12-29, 10 MB bodies in a 1280 by 800 window:

| | JSON records on one line | One long string | Limit |
|---|---|---|---|
| First screen | 26.9 ms | 15.2 ms | 500 ms |
| Until it is formatted | 77 ms | 18 ms | |
| Slowest frame while it is being prepared | 9.5 ms | 3.1 ms | 16 ms |
| Slowest of 700 scrolling frames | 9.2 ms | 5.9 ms | 16 ms |
| Slowest of 84 jumps to the end or start | 6.7 ms | 6.1 ms | 16 ms |

Frames were drawn into memory. The time the screen takes to show them isn't included, and neither is downloading the body.

Not checked: the steps above by a person, the system's clipboard, a screen reader, macOS and Windows.

## Known problems

- With 10 MB of JSON records, the budget test sometimes shows a frame over the limit of 16 ms on a busy laptop (Issue: #53). It isn't the viewer: taking
  a finished part from the worker takes under 0.2 ms. The test draws without a screen, and there Blood waits in each frame until the graphics processor
  is done. Beside 24 busy programs, 16 of 2,735 frames were over the limit. In the ten slowest, that wait took 18 to 27 ms. In 350 frames on a quiet laptop, the
  slowest took 3.3 ms. In a real window, Blood's code doesn't wait there. That wasn't measured.
- On Linux, scripts that the code font and one other font don't have show as empty boxes: Devanagari, Chinese and emoji, for example.
  Blood uses only one fallback font. All of Vectra has this problem. Copying gives the right text.
- Pretty is a second text beside the raw one, so a formatted body takes more than twice its size in memory. `DESIGN.md` asks for one.
- Linux doesn't take more than 4 MB on the clipboard. The viewer says so when a copy fails.
- The raw text isn't coloured, and there is no folding yet.
- Lines wrap in the middle of a word.
- A selection doesn't scroll by itself while the pointer rests outside the text. Moving the pointer scrolls it.
- Formatted text over 256 MB is refused, with a notice, and the raw text is shown. A response takes at most 8 times its size and 256 MB more, see `SPEC.md`.
- A screen reader gets the visible part of the text only.

## Where it lives

- `vectra/json_format.blood`: the formatter.
- `vectra-app/viewer/document.blood`: lines, rows and wrapping. `pane.blood`: caret, selection and scrolling.
  `viewer.blood`: the state. `draw.blood`: painting.
- `vectra-app/viewer/preparer.blood`: the worker threads. `program.blood`: the program that shows a file.
- `scripts/budgets/viewer.py` and `vectra-app/viewer/budget_tests.blood`: the measurements.
