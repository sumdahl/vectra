# Vectra design

This is the source of truth for how Vectra looks and behaves. Read it before building any UI. `SPEC.md` decides what is
built and when, and `AGENTS.md` decides how work is done.

**Status:** design contract, 2026-12-29. No screen described here exists yet. A description is not a claim that a
feature works.

**Must** is a requirement. **Should** may be broken with a reason written in the pull request. Sizes in px are Blood `ui`
points, before display scaling.

Contents: [1 Direction](#1-direction) · [2 Platform limits](#2-platform-limits) · [3 Themes and colour](#3-themes-and-colour) ·
[4 Typography](#4-typography) · [5 Space and shape](#5-space-and-shape) · [6 App shell](#6-app-shell) ·
[7 Request workspace](#7-request-workspace) · [8 Response workspace](#8-response-workspace) ·
[9 Other screens](#9-other-screens) · [10 Components](#10-components) · [11 Interaction](#11-interaction) ·
[12 Keyboard](#12-keyboard) · [13 Accessibility](#13-accessibility) · [14 Performance](#14-performance) ·
[15 Platforms](#15-platforms) · [16 Building UI](#16-building-ui) · [17 Decisions](#17-decisions)

## 1. Direction

Vectra is a developer instrument: a native API client that Postman users understand at once, and that stays fast and
comfortable through a full working day.

It is built with **Blood's native UI**: the `ui` library and its ready-made controls in `ui.kit`, on Linux, macOS and Windows
from one codebase. Blood's theme is Vectra's theme.

### Principles

1. **Clarity.** Every element says what it is for.
2. **Simplicity.** Use the simplest design that solves the problem.
3. **Consistency.** Every screen belongs to one system.
4. **Precision.** Spacing, type, alignment and behaviour are deliberate.
5. **Restraint.** Nothing is added without a reason.

**Match Postman's interface:** its layout, panel positions, tab names, control order and workflow. Someone who knows Postman
should find everything where they expect it. When this document leaves something open, do what Postman does. Never copy its
name, logo, icons, illustrations or text. Learn refinement from Apple, and consistency and accessibility from Google.

### Look

- 90 to 95% of the interface is neutral. Colour means interaction, selection, focus or status.
- Hierarchy comes from type, alignment, spacing and small surface differences, in that order.
- Surfaces are flat. Regions are separated by a surface change or one 1px border, not both unless needed.
- Density is compact but comfortable.

### Prohibited

- **Effects:** gradients, glass or blur, glows, neon, background patterns, animated backgrounds, parallax, bouncing,
  and shadows except the one in section 5.
- **Layout:** hero areas, oversized headings or navigation, cards around every group, excess whitespace, needless
  separators, needless dialogs, generic SaaS dashboard styling.
- **Styling:** decorative illustrations, over-rounded corners, arbitrary colours, mixed icon styles, inconsistent spacing.
- **Behaviour:** hidden primary actions, inconsistent shortcuts, and controls that look real but do nothing.

### Priority

The request workspace is the benchmark. This path must be excellent before other screens get polish:

1. Open Vectra. 2. Pick a collection. 3. Open a saved request. 4. Change its URL. 5. Set params, authorization or
headers. 6. Send. 7. Inspect the response. 8. Save.

**Accepted when** a Postman user completes it without help, and it can also be done with the keyboard alone.

## 2. Platform limits

Checked in the source and README of Blood `ui` 0.0.26, the pinned version. Check them again on every Blood upgrade.

| Limit | Effect on design |
|---|---|
| `ui.kit` controls have fixed colours, heights and system fonts | Accept them. Vectra's own parts copy their look, so everything reads as one system |
| The edge of `ui.kit.field` has low contrast against the background, below 3:1 | Every field has a visible label or placeholder, and Blood's focus ring. Report it to Blood |
| `ui.kit.field` draws its placeholder in the same colour as typed text | Every field has a visible label. Report it to Blood |
| On Linux, the check mark of `ui.kit.callout` in its Ok tone is an empty box when the system font lacks it | Give Ok callouts a title that says it. Report it to Blood |
| Blood 0.0.26 doesn't report whether the system is light or dark, on any platform | System mode asks a small program of the system. See D1 |
| Custom fonts go in extra font slots, which `ui.kit` doesn't use | The interface uses the system font. Only the code font is ours, shipped as a file. On Linux, Blood draws with what Fontconfig calls `sans-serif`, so the installed program has a Fontconfig rule of its own for the desktop's font |
| On Linux, a turn of the mouse wheel is 36 points, and Blood doesn't say whether it was a wheel or a touchpad | Vectra takes exact turns as a wheel, and scrolls three lines of code. See `vectra-app/wheel.blood` |
| Icons are named after Apple's symbols. On Windows, a name Blood doesn't map becomes a dot | Check every icon on every platform. See D4 |
| The editor slows with size: about 1 ms a frame at 36 KB, 5 to 7 ms at 369 KB, 85 ms at 3.8 MB | Vectra has its own code editor for bodies, GraphQL and scripts, and a read-only viewer for responses. See `docs/features/code-editor.md` |
| No syntax colouring found in the editor | Vectra's own editor colours JSON. See D2 |
| No web page renderer found | HTML preview is unproven. See D3 |
| On Linux: no horizontal scrolling | Wrap long lines by default. Never put content where only sideways scrolling reaches it |
| On Linux: no screen reader support, and no input method on Wayland | Known accessibility gaps. State them in the release notes |
| `ui.desktop` file dialogs return `Unsupported` on Linux | Use the XDG desktop portal |
| Reduced motion reporting is reserved, not available | Offer our own Reduce motion setting |
| A one-line field doesn't know where its letters are, and can't select by dragging | `text_input` in `vectra-app/inputs.blood` measures the letters and handles the mouse. Use it for every field |
| Nothing can be scrolled to from code | Draw what was looked for first, or use a list that places its own rows |
| Right and middle clicks work | Context menus and middle-click to close a tab are allowed |

## 3. Themes and colour

### Modes

Settings offers **Light**, **Dark** and **System**.

- Store the choice (`System`) separately from the result (`Dark`).
- System follows the operating system while Vectra runs, within 5 seconds. If the system gives no answer, use Dark and say so in Settings.
- A change applies on the next frame, without a restart. It must keep open tabs, unsaved changes, the environment, editor
  contents, cursor and scroll positions, panel sizes and the current screen.

### Tokens

Read Blood's colours from `ui.Theme.dark()` and `ui.Theme.light()`. Never copy them as numbers. They are listed here only for
reference. Vectra adds a few of its own, in one token file. No other file contains a colour.

**From Blood**

| Token | Dark | Light | Use |
|---|---|---|---|
| `bg` | `#111113` | `#FFFFFF` | Workspace, editors, inputs |
| `surface` | `#18181B` | `#F4F4F5` | Rail, sidebar, header, status bar, menus, dialogs |
| `border` | `#27272A` | `#E4E4E7` | Separators, input edges |
| `text` | `#F4F4F5` | `#18181B` | Main text |
| `muted` | `#A1A1AA` | `#52525B` | Labels, metadata, placeholders |
| `subtle` | `#71717A` | `#71717A` | Edges, decoration, disabled text. Never for text people must read |
| `accent` | `#DC2626` | `#DC2626` | Send, the active tab's line, switches, selection marks |

**Added by Vectra**

| Token | Dark | Light | Use |
|---|---|---|---|
| `hover` | `#28282B` | `#E3E3E4` | Hovered or selected row. Blood's own 7% hover shade over `surface` |
| `pressed` | `#38383B` | `#D2D2D3` | Pressed row. Blood's own 14% shade |
| `selection` | `#2B333F` | `#E4ECF4` | Selected text, search matches |
| `success` | `#7CCD8E` | `#206B38` | Success |
| `warning` | `#E0AE57` | `#7E4F04` | Warning |
| `danger` | `#FB9890` | `#8E3E3A` | Error, destructive action |
| `info` | `#93BAED` | `#215DA5` | Information, links, resolved variables |
| `violet` | `#C0ACE8` | `#5F4696` | PATCH and code literals only, never status |

The four status colours are the ones `ui.kit` uses inside badges, callouts and toasts. `ui.kit` keeps its copies private, but
the same colours are public as the inks of `ui.tokens`, and Vectra reads them there. `hover` and `pressed` are computed as
`ui.kit` does it, with 7% and 14% of white in the dark theme and black in the light one. A test compares all six with a rendered
`ui.kit.badge` and `ui.kit.button`, so a Blood upgrade can't make them differ.

### Red accent and danger

Blood's accent is a strong red, so red can't mean danger by itself:

- **Accent** is a solid fill or a line, and marks what is active or primary.
- **Danger** is the softer red, always as text with an icon or a word such as "Delete" or "Failed", never a solid fill.
- Never put a primary button and a danger button side by side. In a delete dialog, Cancel is secondary and Delete is danger.

This replaces the teal palette in the first brief, because `ui.kit` can't be recoloured in Blood 0.0.26.

### Rules

- `text`, `muted`, `violet` and the status colours reach 4.5:1 on `bg`, `surface`, `hover` and `selection`. On `pressed`, which only
  shows while the mouse is down, light `success` and `info` drop to 4.3:1.
- `accent` is too weak for text: 3.7:1 on dark `surface`. Use it for fills, lines and marks. White text on it reaches 4.8:1.
- `border` is only decorative. Never make it the only sign that something is a control.
- Green is success, soft red is error or destruction, amber is warning, blue is information.
- Status always has text or an icon as well as colour.

### HTTP methods

Coloured text in the mono font, semibold, 11px, never a filled badge. The method's name is always shown.

| Method | Token | Tree label |
|---|---|---|
| GET | `success` | `GET` |
| POST | `warning` | `POST` |
| PUT | `info` | `PUT` |
| PATCH | `violet` | `PTCH` |
| DELETE | `danger` | `DEL` |
| HEAD, OPTIONS, custom | `muted` | `HEAD`, `OPT`, first 4 letters |
| gRPC, MCP, WebSocket | `muted` | `gRPC`, `MCP`, `WS` |

In the menu of methods, each has an icon in its colour before its name, also while the menu is closed.

This is the one place where status colours don't mean status. It keeps Postman's familiar scanning aid without adding
more colours.

### Code

| Part | Token |
|---|---|
| Keys, attributes | `info` |
| Strings | `success` |
| Numbers | `warning` |
| `true`, `false`, `null`, keywords | `violet` |
| Punctuation | `muted` |
| Comments, line numbers | `muted` |
| `{{variable}}` that resolves | `info` with a dotted underline |
| `{{variable}}` that doesn't | `danger` with an underline |

## 4. Typography

**The system font** for the interface, because Blood's controls use it: San Francisco on macOS, Segoe UI on Windows, and the
desktop's own font on Linux, which `scripts/install.sh` looks up. **JetBrains Mono** for technical content: URLs, methods, headers, keys and values, code, bodies.
Ship its file and licence with Vectra. If it fails to load, use the system mono font. Use the edition without ligatures, so that
`!=` in a response looks like the two characters that were sent.

Inter from the first brief isn't used: `ui.kit` can't use it, and two similar sans fonts side by side look like a mistake.

Blood's buttons use 11.5, 13 or 14px text depending on their size. Everything Vectra draws uses this scale:

| Style | Size | Line height | Weight | Use |
|---|---|---|---|---|
| Page heading | 22 | 28 | Semibold | Settings and runner titles, once per screen |
| Section heading | 16 | 24 | Semibold | Settings sections |
| Panel heading | 14 | 20 | Semibold | Dialog and panel titles |
| Body | 13 | 20 | Regular | Default |
| Secondary, label | 12 | 16 | Regular, labels Medium | Labels, tabs, help |
| Metadata, status | 11 | 16 | Regular | Status bar, timestamps |
| Code | 13 | 20 | Regular | Editors, URL, tables |

- Use at most two weights in one region. Never use bold for decoration.
- Times, sizes and counts use tabular figures, so they don't move while changing.
- Never use text smaller than 11px. The editor font size setting ranges from 11 to 20px.
- Cut long names at the end and URLs in the middle. The full value appears in a tooltip and can be copied.

## 5. Space and shape

**Spacing:** 4, 8, 12, 16, 20, 24, 32, 40px, named `spacing-1`, `2`, `3`, `4`, `5`, `6`, `8`, `10`. Use nothing else,
except 1px borders and 2px focus rings.

| Use | Value |
|---|---|
| Icon to its label | 8 |
| Between controls in a row | 8 |
| Inside a panel | 12 |
| Between groups | 16 |
| Between settings sections | 24 |

Blood's controls have fixed heights. Rows drawn by Vectra follow the density setting.

| Height | Value |
|---|---|
| Buttons and the request line | 32, `ButtonSize.Md` |
| Small buttons, toolbars | 26, `ButtonSize.Sm` |
| `ui.kit` menu and checkbox rows | 28 |
| `ui.kit.select` | 34. Use it in forms, not on the request line |
| Tree and table rows | 28, or 24 in Compact |
| Request tabs | 32, or 28 in Compact |

Never use `ButtonSize.Lg` in the workspace. Density never changes type or colour.

**Radius:** 6 for controls, 8 for dialogs and popovers, as in `ui.kit`. Regions of the shell have square corners.

**Border:** 1px.

**Shadow:** only the one Blood's controls draw. Add none. Menus, dialogs, tooltips and
toasts also have an edge, so they don't depend on it.

**Icons:** Vectra's own, in `vectra-app/icons.blood`, drawn as lines of 1.5 on a grid of 16, in `muted`, or in the method's colour for a method. They are the same on every
system and need no files. An icon without a label needs an accessible name. Arrows that open something are 14 wide. See D4.

## 6. App shell

```
┌──────────────────────────────────────────────────────────────┐
│ Header: Vectra  workspace     search / commands     env      │ 40
├────┬──────────────┬──────────────────────────────────────────┤
│    │              │ Request tabs                             │ 36
│ R  │  Sidebar     ├──────────────────────────────────────────┤
│ a  │  collections │ Request: method, URL, Send, Save         │
│ i  │  environments│ Params  Authorization  Headers  Body ... │
│ l  │  history     ├──────────────────────────────────────────┤
│    │              │ Response: status, time, size             │
│    │              │ Body  Cookies  Headers  Test Results     │
├────┴──────────────┴──────────────────────────────────────────┤
│ Status bar                                                   │ 24
└──────────────────────────────────────────────────────────────┘
  48     260
```

| Region | Holds | Size |
|---|---|---|
| Header | Vectra name, workspace selector, search and command field, environment selector | 40 high |
| Activity rail | One icon over its name per area, Settings at the bottom | 88 wide |
| Sidebar | The selected area's list, with its own search and New button | 260 wide, 200 to 480 |
| Tabs | Open requests and other documents | 36 high |
| Request and response | Sections 7 and 8 | Each at least 160 high or 360 wide |
| Contextual panel | Optional: variables in scope, code snippet | 320 wide, closed by default |
| Status bar | Active requests, layout toggle, messages about the workspace such as "Changed on disk" | 24 high |

The header has no sync status or profile, because Vectra has no cloud or accounts. The environment selector is always
visible and shows "No environment" when none is active.

### Activity rail

Order: Collections, APIs, Environments, History, Workspaces, Mock servers, Monitoring, then Settings at the bottom.

**An item appears only when its feature ships.** Never show a disabled or "coming soon" item. In the first releases that
means Collections, Environments, History and Settings. APIs and Monitoring arrive with M7.

Clicking the active item, or the sidebar shortcut, collapses the sidebar. The rail can also be hidden.

### Tabs

- Show the method, name and state. A dot replaces the close button while a tab has unsaved changes, and hovering brings
  the close button back. The tooltip and accessible name also say "unsaved".
- Drag to reorder. Middle-click closes. The context menu has Close, Close others, Close saved, Duplicate and Reveal in
  sidebar.
- Tabs shrink to 120px, then the bar scrolls with the wheel and gains a list button showing every tab.
- Single-clicking a request in the sidebar reuses one preview tab, with its name in italics. Editing or double-clicking
  keeps it.
- Closing an unsaved tab asks: **Save**, **Don't save**, **Cancel**. Closing the window doesn't ask: Vectra keeps drafts
  and restores them.
- On start, restore tabs, drafts, the active tab, environment, and panel sizes. Never resend a request.

### Resizing

The rail and sidebar can collapse, and the request and response areas can be resized or maximised. Drag handles are 1px
with an 8px grab area. Double-click resets, and arrow keys move a focused handle by 16px. Sizes are saved.

| Window width | Layout |
|---|---|
| 1200 and up | Everything. Request and response may sit side by side |
| 900 to 1199 | Request above response. The contextual panel covers the response |
| 640 to 899 | The sidebar collapses and opens over the workspace. Save moves into the More menu |
| Below 640 | Best effort: only the rail collapses further. URL and Send stay visible |

Ask for a minimum window of 640 × 480, but don't rely on it: tiling desktops ignore it. A test window on the maintainer's
Hyprland desktop was tiled to 749px wide. Never scale the whole interface down to fit.

## 7. Request workspace

### Request line

`[Method ▾] [URL ...........................] [Send] [Save] [⋯]`

- A breadcrumb above shows the collection, folder and request name. Click the name to rename it.
- **Method:** GET, POST, PUT, PATCH, DELETE, HEAD, OPTIONS, or type a custom one. After them come gRPC, MCP and WebSocket. The menu is searchable.
- **URL** takes all spare width. Variables are coloured, and hovering one shows its value and scope. Secrets stay masked.
- **Send** is the only primary button in the workspace. While sending it becomes **Cancel**, in the same place and width.
- **More:** Save as, Duplicate, Copy as cURL, Generate code, Delete. Show each only when it works.
- Pasting a cURL command into an empty URL field imports it, with an Undo in the notification.

### Tabs

**Params · Authorization · Headers · Body · Scripts · Settings.** Keep Postman's names. A tab with content shows a count,
or a dot when a count makes no sense, both with an accessible description.

### Key and value table

Params, headers, form fields and variables share one component.

- Columns: enabled checkbox, key, value, description. The delete button appears on hover and on focus.
- There is always one empty row at the end. Typing in it adds the next.
- **Bulk edit** switches to `key: value` lines and back. A leading `//` marks a disabled row. Lines it can't read stay in the text with
  an error. They are never dropped.
- Enter moves down, Tab moves right, and rows can be reordered by dragging or with Alt and the up and down arrows.
- Duplicate keys are allowed. Order is kept.

### Params

- URL and table always match. Pasting a URL with a query fills the table.
- A disabled row leaves the URL but stays in the table.
- Path variables such as `:id` get their own section above query params.
- Values are encoded when sent. Existing percent-encoding isn't encoded twice. The tooltip shows the encoded form.

### Authorization

A type menu on the left, its fields on the right, and one sentence saying what will be sent.

- Types: Inherit from parent, No Auth, Basic, Bearer Token, API Key, OAuth 1.0, OAuth 2.0, JWT, Digest, AWS
  Signature. Show only the types that work.
- Inherit names its source and links to it.
- Secrets are masked. A reveal button shows one field until it loses focus. Masked text can't be copied by accident:
  copying a secret is a separate action.
- Warn, without blocking, when a secret is typed directly instead of using a variable, because it would be saved to a file
  that may be in Git.

### Headers

Generated headers, such as `Host` and `Content-Length`, sit in a collapsed group above, labelled "7 generated". They show
where each came from, can be switched off where that is safe, and aren't editable in place. Adding a header with the same
name overrides it, and the generated row says so.

### Body

Types: none, form-data, x-www-form-urlencoded, raw, binary, GraphQL. Show only the controls for the chosen type.

- **raw** adds a format menu: JSON, Text, JavaScript, XML, HTML. It sets `Content-Type` unless the user set one.
- **form-data** rows choose Text or File. **binary** shows the file name, size and a Replace button. Say so if the file is missing.
- **GraphQL** has query and variables editors.
- Switching type keeps the other types' content until the tab closes.
- JSON errors show the line and reason under the editor. They never block Send: testing bad input is normal.

### Scripts

Two editors: **Pre-request** and **Post-response**. They show errors by line, output, and a link to the supported `pm.*`
functions. A script that runs too long is stopped with a clear message. Imported scripts are marked **Not trusted** and
don't run until the user reviews and allows them for that collection.

### Settings

Per request: timeout, redirects, TLS verification, HTTP version, cookies. Each shows its inherited default. When
verification is off, "TLS not verified" stays visible beside Send as a `ui.kit.badge` in its warning tone.

## 8. Response workspace

### Summary

`200 OK   ·   142 ms   ·   3.4 KB`, on the same line as the tabs and always visible.

- 2xx `success`, 3xx `info`, 4xx `warning`, 5xx `danger`, always with the number and reason.
- Hovering or focusing the time shows DNS, connect, TLS, wait and download. Size shows headers, body, and compressed size.

### States

A blank panel is never allowed. Each state looks and reads differently.

| State | Shows |
|---|---|
| Not sent | "Send a request to see the response", with the shortcut |
| Sending | Elapsed time, phase and Cancel. The last response stays, dimmed and labelled "Previous response" |
| Completed | Summary and body, for every HTTP status including 500 |
| Completed, empty | Summary and "The response has no body" |
| Failed | What failed, why, and what to try. No status code |
| Can't be parsed | Summary, a notice with the line and reason, and the raw body |
| Cancelled | "Cancelled after 1.2 s" and Send again. Neutral colours, not an error |

**A 500 and a network failure are different outcomes.** A 500 is a completed exchange: show the status, body and headers as
usual. A network failure has no response: show the failed phase, such as "Couldn't find the host api.example.com", with an
icon, no status code, and the technical message below. Name DNS, refused connection, timeout and certificate failures
separately.

### Tabs

**Body · Cookies · Headers · Test Results.** Test Results appears once scripts ship. It lists failures first, with the expected and
actual values.

### Body

| Mode | Shows |
|---|---|
| Pretty | Formatted and coloured JSON, XML, HTML or text |
| Raw | The exact text received |
| Preview | Images. HTML depends on D3. Shown only when a preview exists |

- **JSON:** line numbers, fold and unfold objects and arrays with item counts, search, copy value, copy path.
- **Binary:** type, size, first bytes as hex, and Save.
- **Long lines** wrap by default.
- **Large bodies** show the first screen immediately and format in the background. Only visible lines are laid out. If
  formatting is refused because of size, say so and show Raw.
- **Numbers and key order** appear exactly as received. Pretty changes only whitespace.

### Actions

Search, Copy, Save to file, and Wrap lines are icon buttons beside the modes. **Copy response** (status, headers and body)
and **Copy body** are separate. Saving uses the response's file name when it's safe, without folders from the server.

## 9. Other screens

Each opens as a tab unless noted. Milestones are in `SPEC.md`.

### Collections

- The tree has collections, nested folders and requests, 16px of indent per level, and the method before each request.
- Actions: new collection, folder or request, rename in place, duplicate, move, delete, run, import, export.
- All are in the context menu and reachable by keyboard. Dragging shows a line for "between" and a filled row for "into".
- Searching keeps parent folders visible and highlights matches.
- Deleting one saved request offers Undo. Deleting a folder or collection asks first and says how many requests it holds.
- A collection's own tab has Authorization, Variables, Scripts and a description.
- If a file changes on disk while its tab has unsaved edits, show **Keep mine**, **Use the file** and **Compare**. Never
  overwrite silently.

### Environments

- A table of variable, value and Secret, using the shared component.
- Scopes, closest first: local, environment, collection, global. The variables panel shows the winning value and what it
  hides.
- Syntax is `{{name}}` everywhere. Typing `{{` suggests names.
- Secrets are masked everywhere, including history, exports, generated code and error messages.
- An unresolved variable is marked before sending, and Send explains it instead of sending `{{name}}` literally.

### History

Grouped by day, showing method, URL, status and time. Search, and filter by method, status or host. Opening an entry makes
a new unsaved tab. **Send again** is a separate action. Keep 1,000 entries or 30 days by default, whichever is smaller, both
adjustable. Response bodies are not kept in history by default. Clearing asks first.

### Runner

Choose a collection or folder, environment, iterations, delay and a CSV or JSON data file with a preview. While running,
show progress, passes, failures and Stop. Results list each request, and opening one shows what was sent and received. The
summary can be exported.

### Protocols

HTTP, WebSocket, GraphQL, gRPC and Server-Sent Events each get a workspace that fits them, sharing the shell, tables and
viewer.

| Protocol | Workspace |
|---|---|
| WebSocket | Connect and Disconnect, a message composer, and a log with direction, time and size |
| Server-Sent Events | The HTTP request line, with a live event log as the response |
| GraphQL | Query, variables, schema browser |
| gRPC | Service and method picker, message editor, metadata, stream log |

Logs keep a limited number of messages in memory and say when older ones are dropped.

### Settings

A tab with categories on the left and search. Changes apply immediately and are saved.

| Category | Holds |
|---|---|
| General | Startup, default request behaviour, workspace preferences |
| Appearance | Light, Dark, System; editor font and size; density; Reduce motion |
| Editor | Wrapping, line numbers, indentation, syntax colouring, auto-format |
| Network | Proxy, certificates, TLS, timeout, redirects, connections |
| Privacy and security | Secret storage, trusted scripts, local data, history retention |
| Keyboard shortcuts | Searchable list, change, conflict warning, reset one or all |
| Advanced | Logging, diagnostics, performance information, experimental features |

## 10. Components

**Use Blood's control when one exists.** Draw one from `ui` primitives only when the table says so, or when a ticket explains
why the native one can't do the job. Never restyle or copy a `ui.kit` control.

### Native controls

| Need | Use |
|---|---|
| Button, icon button | `ui.kit.button`, `ui.kit.icon_button` |
| Single-line input | `ui.kit.field` |
| Multi-line editor | Vectra's `code_editor`, not `v.editor` |
| Choice in a form | `ui.kit.select` |
| Dropdown and context menu | `ui.kit.menu_with` with `MenuState`, opened by a button or `v.on_right_click`. With icons and shortcuts, as `draw_row_menu` |
| Button of a sidebar | Vectra's `tool_button`: filled, with an icon before its name |
| Checkbox, radio, switch | `ui.kit.checkbox`, `ui.kit.radio_group`, `ui.kit.switch_compact` |
| Section tabs, such as Params and Headers | `ui.kit.tabs` with `.Underline` |
| Two to four modes, such as Pretty and Raw | `ui.kit.segments` |
| Dialog, popover, drawer | `ui.kit.dialog`, `ui.kit.popover`, `ui.kit.drawer` |
| Tooltip | `ui.kit.tooltip_with` with `TooltipState` |
| Notification | `ui.kit.toast_stack` with `ToastQueue` |
| Inline message, empty state | `ui.kit.callout`, `ui.kit.empty_state` |
| Status label, shortcut label | `ui.kit.badge`, `ui.kit.kbd` |
| Progress | `ui.kit.progress_bar`, `ui.kit.spinner` |
| Separator, settings section | `ui.kit.divider_h`, `ui.kit.divider_v`, `ui.kit.section_heading` |

Don't use cards, avatars, accordions or skeletons: they add decoration this design avoids.

### Drawn by Vectra

`ui.kit` has nothing for these. Build them from `ui` primitives, with the tokens in section 3.

| Component | Why |
|---|---|
| Request tabs | Need a method, unsaved dot, close button and dragging |
| Collection tree | No native tree |
| Key and value table | No native table |
| Response viewer | Must lay out only visible lines |
| URL input with coloured variables | Start with `ui.kit.field`. Replace it only if colouring proves possible |
| Activity rail, status bar, resize handles, breadcrumb | Shell parts |

### States of parts Vectra draws

Native controls bring their own states. Ours match them.

| State | Look |
|---|---|
| Hover | `hover` fill |
| Pressed | `pressed` fill |
| Selected | `hover` fill, plus a 2px `accent` mark on the leading edge, or below for a tab |
| Focus | Blood's own ring, through `focus_for`. Never draw another |
| Disabled | 45% opacity and no hover, like `ui.kit`. A tooltip gives the reason if it isn't obvious |
| Error | A `danger` icon and message below |
| Busy | The label says what is happening. The size doesn't change |

### Buttons

| Kind | `ButtonKind` | Use |
|---|---|---|
| Primary | `.Primary` | One per region. Send in the workspace |
| Secondary | `.Secondary` | Save, Cancel, common actions |
| Tertiary | `.Ghost` | Low-priority actions |
| Destructive | `.Danger` | Delete |

### Behaviour

- **Menu:** shows shortcuts beside items. Arrows, typing, Enter and Escape work. A destructive item is last, after a separator.
- **Tooltip:** Blood's delay of 450 ms, and on keyboard focus. Never the only place for essential information.
- **Dialog:** Blood's fixed width of 420. Focus moves in, stays in and returns. The arrow keys move between its buttons. Escape cancels. The safe choice has focus for
  destructive questions. Buttons name the action: "Delete 12 requests", not "OK".
- **Toast:** at most 3, gone after 5 seconds, or 10 with an action. It waits while hovered or focused. Errors that need
  action stay in place near their cause, not in a toast.

## 11. Interaction

- **Forms:** visible labels. Placeholders show an example and never replace a label. Check a field when leaving it, show the error beside
  it, and never clear what was typed.
- **Dialogs** are for decisions that block progress or can lose data. Everything else is edited in place.
- **Routine success** needs no toast when the result is visible. Use one for results that happen elsewhere: "Collection
  imported", "Export completed". "Request saved" is shown by the tab's dot disappearing.
- **Loading** shows where the content will appear, after 200 ms. No full-screen loading. Everything else stays usable.
- **Undo** is better than confirming. Ask first only when undo is impossible or much would be lost.
- **Motion:** none by default. A fade or slide of up to 100 ms is allowed where it explains a change, such as the sidebar
  collapsing. Blood's controls keep their own short animations. Reduce motion turns off all of them, using
`w.prefer(.Instant)`.

### Empty states

One sentence, one action, no illustration.

| Where | Text | Action |
|---|---|---|
| No collections | "Collections keep related requests together." | New collection, Import |
| Empty collection | "This collection has no requests." | New request |
| No history | "Requests you send appear here." | None |
| No environment | "Environments hold values such as a base URL." | New environment |
| No search results | "Nothing matches 'abc'." | Clear search |

### Every screen handles

Initial, empty, loading, success, error, disabled, partial data and unsaved changes. If one can't happen, the ticket says why.

### Writing

Plain words, sentence case, no blame, no exclamation marks. An error says what happened, then what to do: "Couldn't connect to
localhost:8080. Check that the server is running."

## 12. Keyboard

### Rules

- Actions are defined once in a shortcut registry, with a **Primary** modifier: Command on macOS, Ctrl elsewhere. No
  screen checks for Ctrl or Command itself.
- Blood `ui` reports Ctrl as `cmd` on Linux and Windows, and Super as `ctrl`. So a real Ctrl key on macOS, as in Ctrl+Tab, needs its
  own entry in the registry.
- The closest scope wins: open menu or dialog, then the focused component, then the workspace, then the application.
- No two actions in one scope share a shortcut. A test on the registry must enforce this.
- Plain text editing keys always belong to a focused text field.
- Menus and tooltips read their shortcuts from the registry, including customised ones.

### Application

| Action | macOS | Windows and Linux |
|---|---|---|
| New request in the selected collection | Cmd+N | Ctrl+N |
| New blank tab | Cmd+T | Ctrl+T |
| Close tab | Cmd+W | Ctrl+W |
| Save | Cmd+S | Ctrl+S |
| Save as | Cmd+Shift+S | Ctrl+Shift+S |
| Command palette | Cmd+K | Ctrl+K |
| Search workspace | Cmd+Shift+F | Ctrl+Shift+F |
| Settings | Cmd+, | Ctrl+, |
| Toggle sidebar | Cmd+B | Ctrl+B |
| Next tab | Ctrl+Tab | Ctrl+Tab |
| Previous tab | Ctrl+Shift+Tab | Ctrl+Shift+Tab |
| Tab 1 to 5 | Cmd+1 to Cmd+5 | Ctrl+1 to Ctrl+5 |
| Last tab | Cmd+9 | Ctrl+9 |
| New collection | Cmd+Shift+N | Ctrl+Shift+N |
| Search collections | Cmd+Shift+L | Ctrl+Shift+L |
| Next region | F6 | F6 |
| Previous region | Shift+F6 | Shift+F6 |

### Request workspace

| Action | macOS | Windows and Linux |
|---|---|---|
| Send | Cmd+Enter | Ctrl+Enter |
| Cancel request | Cmd+. | Ctrl+. |
| Duplicate request | Cmd+D | Ctrl+D |
| Focus URL | Cmd+L | Ctrl+L |

### Editor or response viewer focused

| Action | macOS | Windows and Linux |
|---|---|---|
| Find | Cmd+F | Ctrl+F |
| Replace, editors only | Cmd+Option+F | Ctrl+H |
| Format, editors only | Shift+Option+F | Shift+Alt+F |

### Tree focused

| Action | All platforms |
|---|---|
| Expand folder, or go to first child | Right |
| Collapse folder, or go to parent | Left |
| Open | Enter |
| Rename | F2 |
| Delete | Delete, or Cmd+Backspace on macOS |

### Conflicts resolved

| Conflict | Decision |
|---|---|
| Primary+Shift+F was both Search workspace and Format JSON | It searches everywhere. Format is Shift+Alt+F, so the result never depends on focus |
| Cmd+H was Replace, but macOS uses it to hide the app | Replace is Cmd+Option+F on macOS |
| Primary+N and Primary+T both made a request | N creates in the selected collection. T opens a blank, unsaved tab |
| Left and Right in the tree and in text | They act on folders only while the tree has focus |
| Primary+Enter inside an editor | It always sends. Enter alone adds a line |

F6, Focus URL, F2, Delete and the table's Alt and arrow keys are additions needed for keyboard-only work. Ctrl+. may be taken by
some Linux input methods, so Cancel must also be a visible button. Test all defaults on each platform before its release.

## 13. Accessibility

- Every action works with the keyboard, in a logical order. F6 moves between regions, and Tab never gets stuck: in a code
  editor, Escape and then Tab leaves it.
- Focus is always visible and never lost: closing something returns focus to what opened it.
- Contrast follows section 3. Colour is never the only sign.
- Every control has a name, role and state through Blood's `describe_*` functions, even on Linux, where they aren't read
  yet.
- Completed and failed requests are announced politely, without moving focus.
- Click targets are at least 24 × 24px.
- Layouts work at 200% display scaling and with the largest editor font.

## 14. Performance

The limits are in `SPEC.md`: 300 ms to a usable window, 16 ms from input to frame, 150 MB idle, 500 ms to open a 10 MB JSON
response without blocking. A two-button test app showed its window in 115 to 152 ms, so Vectra has about 150 ms for its own
startup work.

- `draw` does no I/O, parsing or formatting. It draws prepared data.
- The tree, history, tables, logs and response viewer build only their visible rows.
- Formatting, search and parsing of large bodies run in the background and can be cancelled.
- Several requests can run at once. Each tab shows its own state.
- Keep one copy of a response body. Views refer to positions in it.
- Release a response when its tab closes. When all responses pass a set total, move the oldest ones from background tabs
  to temporary files, readable only by the user.
- An idle window draws no frames and makes no network requests.

## 15. Platforms

Vectra ships on Linux, macOS and Windows from one codebase on Blood's `ui`. It looks the same everywhere, and behaviour
follows the platform. Only Linux has been tested so far: see D6.

| | macOS | Windows | Linux |
|---|---|---|---|
| Primary modifier | Command | Ctrl | Ctrl |
| Window controls | Native | Native, with snapping | The desktop's own. Don't assume there are any |
| Menus | Native menu bar | In the app | In the app |
| File dialogs | A path field for now (#138) | A path field for now (#138) | XDG portal, else a path field |
| Appearance | `defaults`, else Dark | `reg.exe`, else Dark | XDG portal through `busctl` or `dbus-send`, else Dark |
| Scaling | Retina | Per monitor | Fractional, per monitor |

Dialogs put the main action last on macOS and Linux, and first on Windows. On Linux, assume no particular desktop, tray
or window buttons.

## 16. Building UI

### Before starting

1. Read this file, the ticket and the existing code for that area.
2. List the components to reuse. If a new one is needed, the ticket says why.
3. Check section 2 for limits.

### Rules

- Write idiomatic Blood: follow Blood's style guide and lexicon, and the code rules in `SPEC.md`.
- `ui.kit` first, then `ui` primitives. No other UI library, web view or second design system.
- One token file and one shortcut registry.
- No colour, size or shortcut written directly in a screen.
- No control without working behaviour, and no removed behaviour during visual work.
- Don't redesign screens outside the ticket. Don't add a dependency for something `ui` can draw.
- If a platform prevents a rule here, use the closest supported option and record it in section 2.
- If this file is wrong or silent, change it in the same pull request. Don't invent a local style.

### Done when

- [ ] Uses `ui.kit` where section 10 says so, and only tokens elsewhere
- [ ] Builds and passes its headless tests on Linux, macOS and Windows
- [ ] Checked in Light, Dark and after a live switch between them
- [ ] Works by keyboard alone, with visible focus
- [ ] Every state in section 11 is handled
- [ ] Checked at 1440, 1024 and 749px wide, and at 200% scaling
- [ ] Meets the frame limit with realistic large data
- [ ] Tests drive the real `draw` and `on` functions without a window
- [ ] Screenshots of both themes are in the pull request

### Review questions

1. Is each element necessary? 2. Is there a simpler way? 3. Does it match this file? 4. Is the hierarchy clear? 5. Is it equally good
in both themes? 6. Is it predictable? 7. Does it follow desktop conventions? 8. Does it add noise? 9. Is it fast? 10. Would an
experienced developer enjoy using it for hours?

If an element doesn't improve use, remove it.

### Other design documents

Create these when their content outgrows this file, then move the section and leave a link, so no rule exists twice:
`docs/design/COMPONENTS.md` (section 10), `docs/design/KEYBOARD-SHORTCUTS.md` (section 12) and
`docs/design/SCREEN-SPECIFICATIONS.md` (sections 6 to 9).

## 17. Decisions

Approved by the maintainer on 2026-12-29, including Blood's native UI on all three platforms. D1 and D4 still need a test before they are final.

| | Question | Decision |
|---|---|---|
| D1 | How does System mode work on Linux? | Settled in #134: ask the XDG portal with `busctl`, or `dbus-send` without systemd, on a thread of its own. Both come with the system, so no D-Bus code is needed. "No preference" counts as light, because GNOME says that in its light mode. macOS and Windows are asked in the same way |
| D2 | Can the request editor colour syntax? | Settled in #29: Blood's editor can't, and is too slow for large bodies, so Vectra has its own. It colours JSON |
| D3 | How is HTML previewed? | Offer "Open in browser" with a warning that the page can run scripts. Don't embed a browser engine |
| D4 | Are Blood's symbols good enough on all platforms? | No: on Linux they are small letters of a font. Vectra draws its own as lines |
| D5 | When do OAuth 1.0, JWT, APIs and Monitoring arrive? | OAuth 1.0 and JWT in M3. APIs and Monitoring in M7, where monitoring means scheduled runs on this computer |
| D6 | Which platforms? | Linux, macOS and Windows. CI builds and tests all three from the start. Try each by hand before its first release. Blood calls its Windows support experimental, so that release may come later |

---

**Make Vectra beautiful by knowing what to remove.**
