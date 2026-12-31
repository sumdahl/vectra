# Theme and controls

The colours of both themes and the choice between them, the code font, and the first native controls: button, field, callout and Vectra's own row. Issues: #5, #134.

## Try it

1. Run `blood run vectra_app.gallery.main`. A window shows buttons, a field, four messages, four rows and a line of code.
2. Click the field and type `Get user`. Press Tab until "Switch theme" has a ring.
3. Press Enter. Every colour changes at once, and the field still holds `Get user`.
4. Press Tab until a row has a ring, then press Space. The red mark moves to that row.
5. Look at the line of code. Its letters are JetBrains Mono: the zero has a dot or slash inside, and all letters are equally wide.

In Vectra itself:

6. Type `half a url` in the URL field. Press **Settings** at the bottom left, then **Light**. Every colour changes at once, and the text is still there.
7. Close Vectra and start it. It opens in the light theme.
8. Pick **System**. Vectra takes your desktop's theme. Change the desktop between dark and light: Vectra follows within 5 seconds.
9. On Linux, close Vectra and start it with `DBUS_SESSION_BUS_ADDRESS=none`, with **System** picked. It is dark, and Settings says that the desktop doesn't tell.

## How System works

Blood can't tell what the desktop uses. So Vectra asks a program of the system every 5 seconds, on a thread of its own and only while **System** is picked:
`busctl` or `dbus-send` on Linux, `defaults` on macOS and `reg.exe` on Windows. Without an answer within a second, Vectra is dark and says so.
The choice is in the file `theme` in Vectra's settings folder, with the theme that was shown last, so that the window opens in the right one.

## Checked

- Contrast: text, muted, violet and the status colours reach 4.5:1 on the background, surface, hover and selection colours, in
  both themes, and 4.3:1 on the pressed colour.
- The status, hover and pressed colours equal the ones that a rendered `ui.kit.badge` and `ui.kit.button` have.
- Headless: Tab reaches every control that isn't disabled, each has an accessible name, and Enter and Space press them.
- Headless: switching theme keeps the text, the selection and the focus of a field, and typing goes on where it was.
- The font file opens in the real renderer on Linux, and `i` and `W` are equally wide. A file that isn't a font, or is missing,
  gives the system's mono font.
- `scripts/check.sh` fails when a file other than `theme.blood` holds a colour, or when the font isn't the official one.
- `scripts/screens.sh` draws every control and the main window's states in both themes. The pictures were looked at.
- The choice, late answers, a silent desktop and a damaged file: automated tests with a desktop that the test controls.
- On Linux, the real program: it took the theme of a real desktop, followed a stand-in for `busctl` from light to dark and back within 6 seconds,
  and was dark without D-Bus. Following it took no measurable processor time in 20 seconds.
- Not checked: the steps above by a person (a script did them in the installed program, with a stand-in for the desktop in step 8), a real change of the desktop's theme, macOS, Windows, and a screen reader.

## Known problems

- Another window of Vectra that is open keeps its theme until it starts again.
- Dark is the choice at the first start, not System.
- The program looks for `fonts/` beside itself, then for `vectra-app/fonts/` in the current folder. A copy of the program without
  the `fonts` folder uses the system's mono font. Packaging has to copy it.
- Finding the program's own folder is exact on Linux. On macOS and Windows it uses the path the program was started with.
- `ui.kit.field` shows its placeholder in the colour of typed text, and the check mark in the Ok callout is an empty box on the
  maintainer's laptop. Both are Blood's.
- Only the regular weight of the code font is shipped. HTTP methods need semibold: see section 3 of `DESIGN.md`.
- macOS and Windows draw the interface with their own font, and so does a program on Linux that wasn't started by the installed `vectra`.

## Where it lives

`vectra-app/appearance/` has the choice and the question to the desktop. `vectra-app/theme.blood` has every colour, size and font style, and `vectra-app/fonts.blood` loads the font. `vectra-app/row.blood` is
Vectra's own row. `vectra-app/gallery.blood` is the program in the steps above. The font is `JetBrainsMonoNL-Regular.ttf` from
[JetBrains Mono 2.304](https://github.com/JetBrains/JetBrainsMono/releases/tag/v2.304). The archive's SHA-256 is
`6f6376c6ed2960ea8a963cd7387ec9d76e3f629125bc33d1fdcd7eb7012f7bbf`, the same as in Homebrew's catalogue. The interface's font is Inter, from
[Inter 4.1](https://github.com/rsms/inter/releases/tag/v4.1), whose archive has the SHA-256 `9883fdd4a49d4fb66bd8177ba6625ef9a64aa45899767dde3d36aa425756b11e`.
`vectra-app/fonts.conf` makes Blood draw with it on Linux. `scripts/check.sh` compares every font with `SHA256SUMS`.
