This is a Blood package (`package.blood` + `.blood` files).
Run `blood guide` for syntax/laws, `blood guide std` for typed stdlib signatures, and `blood guide list` for all topics.
Run `blood check` and `blood test` after edits (both auto-sync disk).

# Vectra

A fast, native, full-featured API client written in Blood. Read `SPEC.md` before you plan or build anything. Its
architecture and code rules apply to every change. For UI work, `DESIGN.md` is the source of
truth. Look in Blood's own packages before you write something new.

## Workflow: spec first

1. **Spec:** agree the problem, scope and acceptance criteria with the maintainer. Publish it as a GitHub issue.
2. **Tickets:** split it into small issues that each work end to end. Each lists testable acceptance criteria, the files
   it owns and the issues that block it. Label it `ready-for-agent` only when all of that is filled in.
3. **Build:** one ticket, one agent, one worktree, one branch. Tests first.
4. **Review:** a different agent reviews the branch against the ticket and this file.
5. **Document:** add or update the feature's page in `docs/features/`, using the template there. List every known problem.
6. **Finish a milestone:** add `docs/milestones/<milestone>.md` with test phases, steps and pass criteria, and update
   `README.md`. Say which criteria passed, failed or weren't tested.
7. **Merge:** open a pull request with `Closes #N`. Only the maintainer merges.

If the spec turns out wrong, stop and update the issue before the code.

## Parallel agents

- Run tickets in parallel only when they own different files and neither blocks the other.
- Shared contracts, such as the request model and `package.blood`, change in their own ticket, merged before the tickets
  that need them.
- At most 2 agents build at once: one UI build was seen using 1.8 GB of memory on a 16 GB laptop.
- Run one `blood build` at a time in each worktree. A newer one cancels the older one.
- Stay in your worktree. Never edit the main checkout.
- Commit finished work. Uncommitted and ignored files can be lost when a worktree is removed.

## Rules

- Write only idiomatic Blood. Read `blood guide style` and `blood guide naming` first. C is allowed only in the thin libcurl
  and quickjs-ng shims, and Go only in `testserver/`.
- Build the interface with Blood's native `ui` and `ui.kit`, for Linux, macOS and Windows.
- The UI thread never waits for the network, disk or a script.
- Add each user action as a `Command`, so the window, the CLI and the MCP server all get it. See Decision 5 in `SPEC.md`.
- The `vectra` package has no window, network or disk access.
- Never weaken a budget or security rule in `SPEC.md` to make a check pass.
- Commits are authored by the maintainer alone. Never credit an AI tool in commits, pull requests or issues.
- Use only the `sumdahl` GitHub account.
