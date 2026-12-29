# Budgets

A script that measures the real program against the speed and memory limits in `SPEC.md`. Issue: #8.

## Try it

1. Run `./scripts/budgets.py`. Windows open and close by themselves, and every line starts with `ok`.
2. Run `VECTRA_LIMIT=0 ./scripts/budgets.py launch`. It prints `BROKEN`, and `echo $?` prints 1.

## Checked

On the maintainer's laptop, 2026-12-29, with the screen locked:

| Budget | Middle | Worst | Limit |
|---|---|---|---|
| Launch to first frame, 10 runs | 114.6 ms | 133.2 ms | 300 ms |
| Idle memory, 3 runs | 55.7 MB | 55.8 MB | 150 MB |
| Idle processor use, 3 runs | 0.0% | 0.0% | 1% of one core |
| Added to a request compared with `curl`, 200 runs | 3.9 ms | 7.9 ms | 5 ms |

An impossible limit fails with status 1, and a missing desktop is reported with status 2 instead of passing.

## Known problems

- The memory limit is for 1,000 saved requests, which Vectra can't save yet. Today's number is for an empty window.
- Memory is Vectra's own plus its share of libraries. Memory on the graphics card isn't counted.
- The middle value decides. The worst send was over the limit.
- Most of the time added to a request is the window looking for results every 4 ms. The time to draw the result isn't included.
- Launch and idle can be measured only on Hyprland, so CI doesn't run them.
- Typing is measured in the [code editor](code-editor.md) and scrolling in the [response viewer](viewer.md) only.

## Where it lives

`scripts/budgets.py` runs every file in `scripts/budgets/`. Add a budget by adding a file there.
