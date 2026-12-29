# Security

Sendurel is an experiment, and version 0.1 is for testers. Do not rely on it to protect anything yet. [What the compiler promises and trusts](docs/toolchain/07-promises-and-trust.md) lists the known holes.

## Reporting

Please report a fault that could be used for an attack in private, not as an issue:

- On GitHub, open the tab **Security** of this repository and choose **Report a vulnerability**.

Say which version and target you used, and give a program that shows the fault if you can. The project has one maintainer, so an answer may take some days.

## What counts

- A program with no `unsafe` and no foreign code that reads or writes memory it should not.
- An archive that `std/archive` unpacks outside its folder, a path that leaves the folder of `fs.rooted`, and the like in `std/`.
- A tool that runs code of a dependency which the manifest did not allow.

A compiler that crashes on a wrong program is a normal fault: open an issue.

## Versions

Only the newest release gets fixes. The files of others that the repository carries, and their versions, are in [vendor/](vendor/README.md).
