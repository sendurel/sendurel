# sndl/suite-reject

The programs that must not compile, under `data/`. `tests/list.md` lists them.

One test runs over all of them. It compares what the checker says with the message kept in `baselines/`, word for word. `sndl test tests/reject --accept` writes the new messages; read what changed before it is committed.

The line `// expect:` of a program has the part of the message that the program is about.
