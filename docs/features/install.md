# Install on Linux

Puts Vectra in the application menu, and `vectra` and `vectra-cli` in `~/.local/bin`. Issue: #110.

## Try it

| Step | What you should see |
|---|---|
| 1. Install what [the README](../../README.md) lists for your system | |
| 2. `./scripts/install.sh` | "Installed." It never asks for a password |
| 3. Open the application menu and type `vectra` | Vectra with its icon. It opens a window |
| 4. In a new terminal, `vectra-cli --help` | The commands |
| 5. Start Vectra, and run the script again while it is open | The open window keeps working. The next start is the new version |
| 6. `./scripts/install.sh --remove` | It is gone from the menu. `~/.config/vectra` and your collections are still there |

It passes when every step matches.

## Good to know

- The programs are in `~/.local/lib/vectra`. `PREFIX=/some/folder` installs somewhere else.
- It never replaces or removes a file that it didn't install. The links in `~/.local/bin` show that the rest is its own. So when both are gone, it stops and names what is in the way.
- Vectra uses the desktop's font, as `gsettings` tells it while installing. After choosing another font, run the script again. Without `gsettings`, it is what Fontconfig calls `sans-serif`. To choose yourself, start Vectra with your own `FONTCONFIG_FILE`.
- Programs that Vectra starts, such as a browser that wasn't open yet, get the same font rule.
- Clang 23.1.0 to 23.1.6 can build wrong code when it optimises for speed. With those, the script builds for size, which Blood says isn't affected. `blood build --release` alone doesn't do that, and warns.
- The script builds from the source. There are no packages to download yet, and nothing for macOS and Windows.

## Checked

- Installing into a folder with a space, a refused install over another program, and removing. CI installs and removes it too.
- `scripts/test_install.sh`: files of somebody else in each place, a file beside the programs, a build that fails, a new version, and the desktop's font. It uses a stand-in for the compiler.
- The installed program ran from another folder for four seconds, with settings of its own.
- **Not checked:** the application menu itself, and the steps by a person.
