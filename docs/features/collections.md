# Collections

Folders and requests in the user's order, saved as one TOML file for each request. This part works on text and paths.
[Storage](storage.md) reads and writes the disk. Issue: #16.

A collection is a folder:

    collection.toml        name, description, order, variables, auth, scripts
    Get user.toml          one request
    Get user - Found.example.json   the large body of its example "Found"
    Admin/folder.toml      the same fields as collection.toml
    Admin/Delete user.toml

`order` lists the files and folders as the user arranged them. A file that it doesn't list comes last.

[Examples](examples.md) of a request are in its own file. Only a body that is large or isn't text has a file beside it.

## Try it

There is nothing to see yet. Run `blood test vectra/collection_files_tests.blood`: every test passes.

## Checked

- Automated tests: the exact text of a request and a collection, 400 random collections read back the same and written again as
  the same bytes, safe file names, files changed by hand, Windows line ends, secrets, and broken or hostile files.
- By hand, on Linux: Python's own TOML parser accepted all 326 files of 60 random collections. In a test build, writing 1,000
  small requests took 5 ms and reading them 8 ms.
- Not tested: real files on macOS or Windows.

## Known problems

- Folders can be 50 deep, and a file 32 MiB. Anything beyond that is refused when it is written, too.
- Long names in deep folders can pass the path limit of the system, which is 260 characters on many Windows computers.
- Two requests with one name get `Name.toml` and `Name 2.toml`. Deleting or moving the first one renames the second file.
- Two names that differ only in how Unicode composes a letter can still collide on macOS, in Korean for example. Latin and
  Japanese letters are handled.
- A field that Vectra doesn't know is an error, so that saving never loses it. An older Vectra can't open files with newer fields.
- Comments in a file are lost when it is saved.
- The value of a secret variable is returned apart from the files, by folder path and name. Renaming the folder by hand loses it.
- A password or token typed straight into the auth fields is saved in the file, except for [OAuth 2.0 and digest](oauth.md), and [AWS, JWT and OAuth 1.0](signing.md). The window must warn about that.
- Whether a script is trusted isn't saved. [Storage](storage.md) says where it belongs.

## Where it lives

`vectra/collection.blood` has the types, `vectra/collection_files.blood` turns a collection into files and back,
`vectra/request_file.blood` and `vectra/toml_fields.blood` hold the format, and `vectra/file_names.blood` makes the names.
