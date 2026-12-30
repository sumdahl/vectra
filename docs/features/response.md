# Response

Everything about a response besides its text: headers, cookies, what took the time, search, copying, saving, images and binary data.
The text itself is in [Response viewer](viewer.md). Issue: #23.

## Try it

Start the test server and Vectra as in [Sending](sending.md). `HTTP` is the `http` address it prints. Ctrl is Cmd on macOS.

| Step | What you should see |
|---|---|
| 1. Send `HTTP/response-headers?Set-Cookie=a%3D1%3B%20Path%3D%2F&X-Test=yes` | "Cookies (1)", and "Headers" with a count |
| 2. Open Cookies, then Headers | `a = 1` with `Path=/` below it. The headers in the order received |
| 3. Rest the pointer on the time, then on the size | DNS, Connect, TLS, Wait and Download. Then the size of the headers and the body |
| 4. Send `HTTP/gzip`. Press the size | "Received, compressed" is smaller than the body |
| 5. Send `HTTP/vectra/json?size=10485760`. Press Ctrl+F and type `price` | The number of matches grows quickly. The first match is selected, and the others are marked |
| 6. Press Enter twice, then Shift+Enter, then Escape | The second and third match, the second again, and the search closes |
| 7. Press Copy response, and paste it elsewhere. Use a small response on Linux | The status, the headers and the body |
| 8. Send `HTTP/image/png` | The image, with its type, size and pixels. Bytes shows its first bytes |
| 9. Send `HTTP/bytes/9000` | The type, the size and the first 4096 bytes |
| 10. Press Save to file, then Enter | "Saved as", with a path in your download folder |
| 11. Press Enter again | A second file, with a number in its name. The first one hasn't changed |
| 12. Type `../../x` as the file name and save | A file directly in the chosen folder |
| 13. Do steps 2, 3, 7 and 10 with Tab, Enter, Space and Escape only | Everything works |

It passes when every step matches.

## Checked

Automated tests on Linux:

- Counts, cookies with their attributes, headers in order, and the text that Copy response gives.
- Each phase, the size of the headers and body, and the size before decompression, also from the Go test server.
- Search finds the same as trying every place, for random text. A match on the border between two search steps is found once. Next and
  previous go around.
- Sixteen hostile file names, such as `../x`, `/etc/passwd`, `C:\x`, `CON` and names with zero bytes, stay directly in the chosen
  folder. An existing file or link is never written to or replaced.
- PNG, JPEG and WebP images from the test server are decoded. A cut image, and one that claims billions of pixels, show their bytes.
- Looking at every part, searching, copying and saving work with the keyboard alone, through the real window code. The system's
  clipboard was replaced for this.
- Every part was drawn with the real renderer in both themes, at 1280 and 700 points wide, and looked at.

`./scripts/budgets.py viewer`, on the maintainer's laptop, 2026-12-29, with a limit of 16 ms for each:

| | JSON records, 10 MB | One string, 10 MB |
|---|---|---|
| Slowest frame during a search | 4.8 ms | 3.1 ms |
| Slowest step of the search | 0.5 ms | 0.4 ms |
| Whole search, with a frame after each step | 63 ms | 10 ms |

Handing the largest image, 2048 by 2048 pixels, to the window took 3.7 to 14.0 ms in four runs.

Not checked: the steps above by a person, the system's clipboard, a screen reader, macOS and Windows.

## Known problems

- The folder is typed, because Blood has no file dialog on Linux. It starts as the download folder, and then the last one used.
- Search ignores case for ASCII letters only, and counts up to 1,000,000 matches. While it is still counting, the number ends in `+`.
- SVG is shown as text. Only the first picture of an animation is shown. AVIF isn't supported. A photo's rotation is ignored.
- Images over 32 million pixels aren't shown. Those with an edge over 2048 pixels are shown smaller. Saving keeps the original.
- The size of the headers is their size as text. HTTP/2 sends them smaller.
- Copy response has the type and size in the place of a body that isn't text.
- The Cookies tab shows what this response sets. The kept [cookies](cookies.md) are behind the button beside Send.
- Saving copies the body once in the window's own thread before a worker writes it.

## Where it lives

- `vectra-app/response/response.blood`: the state. `view.blood`: what is drawn. `cookies.blood` and `file_name.blood`: cookies, names and
  writing the file.
- `vectra-app/viewer/search.blood`: search. `binary.blood`: first bytes and images. `preparer.blood`: the worker threads that decode and
  save.
- `vectra-app/tabs/clipboard.blood`: hands images to the window.
