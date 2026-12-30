# Storage

Saves collections, environments and secret values to the disk, and loads them again. Issue: #28.

A workspace is a folder that the user picks:

    collections/Shop/collection.toml   a collection, as described in collections.md
    collections/Shop/Get user.toml
    environments/Staging.toml          one environment
    globals.toml                       the global variables, in the same format
    .vectra/.gitignore                 keeps everything in .vectra out of Git
    .vectra/secrets.toml               the secret values, which only the user can read

An environment is a name and its variables. A secret variable is there without its value:

    name = "Staging"
    variables = [
      { name = "host", value = "a.test", description = "Where" },
      { name = "token", secret = true },
    ]

- **Only what changed is written.** A file edited by hand keeps its comments until the same request is changed in Vectra.
- **Saving or deleting one request** is a save of its collection with that request changed or gone.
- **Changes by another program are never lost.** If a file that a save would replace or remove was changed, added or removed since
  it was loaded, the save fails before it changes anything, and names the file.
- **Each file is replaced in one step**, after its new contents are on the disk. If a save stops half way, repeating it finishes it.
- **Two saves at the same time wait for each other**, also in two Vectra programs.
- **Symbolic links inside the workspace are never followed.** They are listed as problems. The workspace itself can be a link.
- **Secret values aren't saved into a file that Git already has.** The ignore rule doesn't work for such a file, and a repository from
  somebody else can bring one. The save fails, and says to run `git rm --cached .vectra/secrets.toml`.

## Trusted scripts

Whether a script is trusted is **not** in the workspace, not even in `.vectra`. A repository can contain a `.vectra` folder, so
someone could send a collection that trusts its own scripts. Vectra's own settings folder has it. [Scripts](scripts.md) says how.

## Try it

There is nothing to see yet. Run `blood test vectra/store`: every test passes.

## Checked

- Automated tests, in memory: loading back the same, saving one request, renaming, deleting, broken files, files from other
  programs, and a changed ignore rule.
- Automated tests, in a real temporary folder on Linux: file permissions, symbolic links, and two saves at the same time.
- Automated tests, on Blood's simulated disk: a power loss at every step of a save and of a rename, and a full disk. The power loss
  tests fail if the code doesn't wait for the disk, and the test with two saves fails without the locks.
- 1,000 requests loaded in 24 ms from an SSD in a test build, just after they were written. An automated test fails at 200 ms.
- By hand: Git ignored everything in a `.vectra` folder with this rule.
- Not tested: macOS and Windows, a network drive, and loading right after the computer starts, when no file is in memory.

## Known problems

- The first save of 1,000 requests took 1.5 s on an SSD, because it waits for the disk after each file. Later saves write only
  what changed.
- A request's file is named after the request, so a file added by hand is renamed when its collection is next saved, and its
  comments are lost.
- The names of requests with the same name depend on their order. Swapping two of them and losing power half way can lose one.
- After a power loss during a rename, the collection can be there under both names.
- Files next to a broken one can be saved. The broken file stays, but loses its place in `order`.
- A folder whose own file is broken shows its requests without auth, and its collection can't be saved until that file is repaired.
- Whether Git has `.vectra/secrets.toml` is read from Git's list of files. In version 4 of that list, which Git writes only when it is
  set up to, Vectra doesn't find it. Secret values that were saved before the file was added to Git aren't noticed until one changes.
- On Windows, secret values have the permissions of the folder around them.
- When only the case of a name changes, macOS and Windows see one file. The code handles that, but no test covers it.
- A crash can leave a hidden file with `.blood-tmp-` in its name. It is safe to delete.
- Links are checked just before a file is used. A program that runs as the same user could swap one in at that moment.
- A save needs file locks, which some network drives don't have.
- There is no limit on the number of files, so a huge folder takes long and uses much memory.

## Where it lives

`vectra/collections.blood` and `vectra/secrets.blood` have the services and their types, and `vectra/environment_file.blood` the
environment's format. In `vectra/store`, `collections_files.blood` loads and saves, `secrets_files.blood` keeps the secret values,
and `workspace_files.blood` has the safe reads and writes that both use. For tests, `Collections.Memory` runs the same
code on a file system in memory.
