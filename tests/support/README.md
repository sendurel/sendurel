# sndl/suite

What the packages of the suite share.

- `programs(dir)` gives the programs under a folder: each file, and each folder that is a package.
- `messagesOf(path)` gives the messages of the checker about one of them, as `sndl check` prints them.

It uses the checker as a library, so a test starts no process.
