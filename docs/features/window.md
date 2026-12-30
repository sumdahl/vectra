# Window

Opens a native window titled "Vectra". It is the base for every other screen. Issue: #2.

## Try it

1. Run `blood run vectra_app.main`. A dark window opens with one empty tab.
2. Resize it. The layout fills the window.
3. Press Ctrl+Q, or Cmd+Q on macOS. The window closes.
4. Run it again and close it from the desktop. `echo $?` prints 0.

## Checked

- Headless tests: the layout fills the window, Ctrl+Q quits, and Q alone doesn't.
- Linux with Hyprland: a native Wayland window opened, and closing it from the desktop exited with status 0. Without a desktop session, the program printed help and exited with status 2.
- Not checked: the steps by a person, macOS, Windows, and a computer without a graphics driver.

## Known problems

- The window asks for at least 640 x 480. A tiling desktop can make it smaller, and then parts don't fit.

## Where it lives

`vectra-app/main.blood` starts the program and `vectra-app/window.blood` opens the window. `vectra-app/shell.blood` has its state, messages and layout.
