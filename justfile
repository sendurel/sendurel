# sndl task runner. `just` lists the recipes.

# List the recipes
default:
    @just --list --unsorted

# Start Claude Code as a named session, with sibling repos added when they're cloned next to this one (extra arguments are passed through)
[group('dev')]
[positional-arguments]
claude *args:
    #!/bin/sh
    # Sibling repos to add when present, relative to this repo (e.g. "../api ../specs"); empty for none
    siblings=""
    # Session name: the repo's folder, or <repo>-<worktree> inside a Claude worktree
    case $PWD in
      */.claude/worktrees/*) repo=${PWD%%/.claude/worktrees/*}; name=${repo##*/}-${PWD##*/} ;;
      *) repo=$PWD; name=${PWD##*/} ;;
    esac
    for d in $siblings; do
      if [ -d "$repo/$d" ]; then set -- --add-dir "$repo/$d" "$@"; fi
    done
    CLAUDE_CODE_ADDITIONAL_DIRECTORIES_CLAUDE_MD=1 exec claude --name "$name" "$@"

# Run random programs on the interpreter and as native code, and report each difference (arguments go to run.py)
[group('dev')]
[positional-arguments]
generated *args:
    @python3 tools/generated/run.py "$@"

# Run the quick checks: the linters of the workflow, the scripts and the pages, and the checks that need no build (arguments go to check.sh)
[group('dev')]
[positional-arguments]
check *args:
    @bash tools/lint/check.sh "$@"

# Have git run the quick checks, with the sign-off, before each push
[group('dev')]
hook:
    @bash tools/lint/hook.sh
