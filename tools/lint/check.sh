#!/bin/bash
# tools/lint/check.sh [--signoff] [--no-tool]
# The checks that take about a minute, before a push
# and as the first job of CI:
#   workflow  actionlint over .github/workflows, and
#             over the lines a step runs
#   shell     shellcheck over the .sh files, from a
#             warning up; .shellcheckrc has what is
#             left out
#   python    ruff with the rules of ruff.toml
#   pages     tools/lint/pages.py: links and fences
#   changes   the rules of tools/ci/changes.sh
#   plan      the rules of tools/ci/plan.py
#   list      tests/list.md is the list of the programs
#   notices   THIRD-PARTY-NOTICES names what the
#             archives carry
# With a tool, SNDL or out/ci/sndl or out/p9/sndl,
# also, unless --no-tool is given:
#   fmt       the source is in the layout of `sndl fmt`
#   examples  the examples of the pages
# --signoff looks for the sign-off in the commits that
# origin/main does not have. vendor/ is not checked.
# tools/lint/tools.sh fetches the linters. All checks
# run; it exits with 1 when one fails. Run from the
# root.
set -uo pipefail
signoff=0; tool=1
for a in "$@"; do
  case $a in
    --signoff) signoff=1 ;;
    --no-tool) tool=0 ;;
    *) echo "usage: check.sh [--signoff] [--no-tool]" >&2; exit 2 ;;
  esac
done
bash tools/lint/tools.sh || exit 1
PATH=$PWD/out/lint/bin:$PATH
L=out/lint/log
mkdir -p $L
bad=0

# run <name> <command...>
run() {
  n=$1; shift
  s=$SECONDS
  if "$@" > "$L/$n.log" 2>&1; then
    echo "ok   $n, $((SECONDS - s)) s"
  else
    bad=1
    echo "FAIL $n, $((SECONDS - s)) s"
    head -60 "$L/$n.log"
  fi
}

# the tracked files of a kind, but vendor/
files() { git ls-files -z "$@" | grep -zv '^vendor/'; }

shell() { files '*.sh' | xargs -0 shellcheck -S warning -f gcc; }
python() { files '*.py' | xargs -0 ruff check -q --no-cache; }

run workflow actionlint
run shell shell
run python python
run pages python3 tools/lint/pages.py
run changes bash tools/ci/changes.sh --self-test
run plan python3 tools/ci/plan.py --self-test
run list python3 tests/list.py --check
run notices python3 dist/release/stage.py --notices --check

if [ $tool = 1 ]; then
  for t in "${SNDL:-}" out/ci/sndl out/p9/sndl; do
    if [ -n "$t" ] && [ -x "$t" ]; then
      SNDL=$(realpath "$t")
      export SNDL
      run fmt bash tools/ci/fmt.sh
      run examples bash tools/ci/internals.sh docs
      tool=2
      break
    fi
  done
  [ $tool = 2 ] || echo "     no tool: fmt and examples are left to CI"
fi

if [ $signoff = 1 ]; then
  if git rev-parse -q --verify origin/main > /dev/null; then
    run signoff tools/ci/signoff.sh origin/main
  else
    echo "     no origin/main: the sign-off is left to CI"
  fi
fi
exit $bad
