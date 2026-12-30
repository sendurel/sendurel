# The quick checks

`bash tools/lint/check.sh`, or `just check`, runs the checks that take about a minute. CI runs the same script as its first job, and starts nothing else when it fails.

| Check | What it asks |
| --- | --- |
| `workflow` | `actionlint` over `.github/workflows`, with `shellcheck` over the lines a step runs |
| `shell` | `shellcheck` over the `.sh` files, from a warning up |
| `python` | `ruff` over the `.py` files, with the rules of `ruff.toml` |
| `pages` | A link to a file or a heading of the repository finds it, and a fence that opens is closed |
| `changes` | The rules of `tools/ci/changes.sh` |
| `plan` | The rules of `tools/ci/plan.py` |
| `list` | `tests/list.md` is the list of the programs |
| `notices` | `THIRD-PARTY-NOTICES` names what the archives carry |
| `fmt` | The source is in the layout of `sndl fmt` |
| `examples` | The examples of the pages are read by the parser |

The last two need a built tool: `SNDL`, `out/ci/sndl` or `out/p9/sndl`. With none they are left to CI.

## The rules

The linters ask for what points at a fault, not for a layout.

- `.shellcheckrc` names the four findings that are left out, each a way these scripts write on purpose. A line that means what `shellcheck` warns of says so above it:

  ```
  # shellcheck disable=SC2010  # why
  ```

- `ruff.toml` names the rules: a script that does not parse, a name that is not there, an import that nothing uses.
- `pages.py` follows no link to another site. `pages.py --wide` also names each code line of `docs/` over 45 columns, and fails nothing.
- `vendor/` is not checked.

## The linters

`tools.sh` fetches `actionlint`, `shellcheck` and `ruff` into `out/lint/bin`, each at the version it names, and checks the sha256 of each archive. It has them for Linux on x64 and arm64 and for macOS on arm64. On Windows, run the checks in WSL.

To move to a new version, change the version in `tools.sh` and the three sums of its line.

## Before a push

`just hook` has git run the checks before each push from the checkout, with the sign-off of the commits that `origin/main` does not have. `bash tools/lint/hook.sh --remove` takes the hook away, and `git push --no-verify` passes it once.
