# Budgets

A script that measures the real program against the speed and memory limits in `SPEC.md`. Issue: #8.

## Try it

1. Run `./scripts/budgets.py`. Windows open and close by themselves, and every line starts with `ok`.
2. Run `VECTRA_LIMIT=0 ./scripts/budgets.py launch`. It prints `BROKEN`, and `echo $?` prints 1.

## Checked

On the maintainer's laptop, 2026-12-29, with the screen locked:

| Budget | Middle | Worst | Limit |
|---|---|---|---|
| Launch to first frame with 1,000 saved requests, 10 runs | 179.3 ms | 221.4 ms | 300 ms |
| Idle memory with 1,000 saved requests, 3 runs | 59.4 MB | 59.5 MB | 150 MB |
| Idle processor use, 3 runs | 0.0% | 0.0% | 1% of one core |
| Added to a request compared with `curl`, 200 runs | 3.9 ms | 7.9 ms | 5 ms |
| Slowest frame while 5,000 requests with [examples](examples.md) open, 48 frames, 2026-12-30 | | 6.8 ms | 16 ms |
| Slowest frame while their folders open, 71 frames | | 5.3 ms | 16 ms |
| Slowest frame while they scroll, 40 frames | | 5.0 ms | 16 ms |
| Slowest frame that changes and saves one of them, 11 frames. Before #126 it was 18.4 ms | | 5.7 ms | 16 ms |
| Slowest frame until that is written, 429 frames | | 5.5 ms | 16 ms |

An impossible limit fails with status 1, and a missing desktop is reported with status 2 instead of passing.

## Known problems

- The 1,000 requests are small and in one closed collection. The check makes its own workspace, and fails if Vectra didn't load it.
- Launch was measured while other programs were building. The first frame doesn't wait for the workspace to load.
- Memory is Vectra's own plus its share of libraries. Memory on the graphics card isn't counted.
- The middle value decides. The worst send was over the limit.
- Most of the time added to a request is the window looking for results every 4 ms. The time to draw the result isn't included.
- Launch and idle can be measured only on Hyprland, so CI doesn't run them.
- Typing is measured in the [code editor](code-editor.md) and [GraphQL](graphql.md), and while [unsaved tabs](keep-work.md) are kept, and scrolling in the [response viewer](viewer.md) only.

## Where it lives

`scripts/budgets.py` runs every file in `scripts/budgets/`. Add a budget by adding a file there.
