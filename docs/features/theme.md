# Theme and controls

The colours of both themes, the code font, and the first native controls: button, field, callout and Vectra's own row. Issue: #5.

## Try it

1. Run `blood run vectra_app.gallery.main`. A window shows buttons, a field, four messages, four rows and a line of code.
2. Click the field and type `Get user`. Press Tab until "Switch theme" has a ring.
3. Press Enter. Every colour changes at once, and the field still holds `Get user`.
4. Press Tab until a row has a ring, then press Space. The red mark moves to that row.
5. Look at the line of code. Its letters are JetBrains Mono: the zero has a dot or slash inside, and all letters are equally wide.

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
- Not checked: the steps above by hand, macOS, Windows, and a screen reader.

## Known problems

- Vectra has no setting for the theme yet, and doesn't follow the system. See D1 in `DESIGN.md`.
- The program looks for `fonts/` beside itself, then for `vectra-app/fonts/` in the current folder. A copy of the program without
  the `fonts` folder uses the system's mono font. Packaging has to copy it.
- Finding the program's own folder is exact on Linux. On macOS and Windows it uses the path the program was started with.
- `ui.kit.field` shows its placeholder in the colour of typed text, and the check mark in the Ok callout is an empty box on the
  maintainer's laptop. Both are Blood's.
- Only the regular weight is shipped. HTTP methods need semibold: see section 3 of `DESIGN.md`.

## Where it lives

`vectra-app/theme.blood` has every colour, size and font style, and `vectra-app/fonts.blood` loads the font. `vectra-app/row.blood` is
Vectra's own row. `vectra-app/gallery.blood` is the program in the steps above. The font is `JetBrainsMonoNL-Regular.ttf` from
[JetBrains Mono 2.304](https://github.com/JetBrains/JetBrainsMono/releases/tag/v2.304). The archive's SHA-256 is
`6f6376c6ed2960ea8a963cd7387ec9d76e3f629125bc33d1fdcd7eb7012f7bbf`, the same as in Homebrew's catalogue.
