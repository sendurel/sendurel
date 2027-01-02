#!/bin/bash
# tools/ci/internals.sh [part]
# The checks of the compiler's libraries that no
# test block has: they compare whole trees of
# source, or need a tool of a library. SNDL is the
# tool (default out/ci/sndl). It first builds the
# tools it needs into out/. The parts:
#   front    the parser, the core, the text form
#   form     std and the compiler to the form, as
#            text and binary, and back
#   passes   the passes over the test programs
#   run      the interpreter, growth, memory
#   tool     the command line, the encoders, and the
#            tables of Windows programs
#   docs     the examples of the pages alone, which
#            `front` has too
# With no part it runs all. The part `tool` needs
# llvm-mc and llvm-objdump. Exits with 1 when a
# check fails, after all have run. Run from the
# root.
export SNDL=$(realpath "${SNDL:-out/ci/sndl}")
export SNDL_HOME=$(pwd) SNDL_CONFIG=
# CI names the archive's target in it, and the
# checks take names of their own
unset TARGET
part=${1:-all}
log=out/ci/internals
mkdir -p $log
rm -f $log/failed
bad=0

# tool <library> <path> [option...]: builds the
# library's tool
tool() {
  lib=$1; out=$2; shift 2
  mkdir -p "$(dirname "$out")"
  "$SNDL" build "$@" "compiler/$lib/tools/main.sndl" \
    -o "$out" > "$log/build-$lib.log" 2>&1 || {
      bad=1; echo "FAIL the tool of $lib is not built"
      tail -20 "$log/build-$lib.log"; }
}

# run <name> <command...>
run() {
  n=$1; shift
  s=$SECONDS
  if "$@" > "$log/$n.log" 2>&1; then
    echo "ok   $n, $((SECONDS - s)) s"
  else
    bad=1; : > "$log/failed"
    echo "FAIL $n, $((SECONDS - s)) s"
    tail -30 "$log/$n.log"
  fi
}

# in_part <part>: this part is asked for
in_part() { [ $part = "$1" ] || [ $part = all ]; }

if in_part front; then
  tool syntax out/p1/syntax
  tool core out/p3/core
  tool form out/p3/form
  run syntax-outcomes sh compiler/syntax/scripts/check-outcomes.sh
  run syntax-print sh compiler/syntax/scripts/check-print.sh
  run syntax-tolerant sh compiler/syntax/scripts/check-tolerant.sh 400
  run syntax-docs sh compiler/syntax/scripts/check-docs.sh
  # the parts `form` and `passes` take the other
  # groups through the core
  run core sh compiler/core/scripts/check-core.sh --group cases
  run form-text sh compiler/form/scripts/check-text.sh
fi

if [ $part = docs ]; then
  tool syntax out/p1/syntax
  run syntax-docs sh compiler/syntax/scripts/check-docs.sh
fi

if in_part form; then
  tool form out/p3/form
  cp out/p3/form out/p3/lower
  # the tool with all it uses: the compiler and the
  # packages of std that it needs. The part `passes`
  # lowers the test programs. check-lower.sh and
  # check-sndf.sh with no group take every source by
  # itself, which is about an hour of a processor
  run form-cli sh -c \
    'out/p3/form lower --check --all cli > /dev/null' &
  run binary-cli out/p3/form sndf --all cli &
  wait
  run form-std sh compiler/form/scripts/check-lower.sh \
    --group std
  run binary-std sh compiler/form/scripts/check-sndf.sh \
    --group std
fi

if in_part passes; then
  tool passes out/p7/passes
  # check-loops.sh and check-chains.sh compare
  # these two
  tool machine out/p6/machine
  tool eval out/p3/eval
  run passes-counts sh compiler/passes/scripts/check-counts.sh
  run passes bash compiler/passes/scripts/check-passes.sh
  run passes-loops sh compiler/passes/scripts/check-loops.sh
  run passes-chains sh compiler/passes/scripts/check-chains.sh
  run passes-left sh compiler/passes/scripts/check-left.sh
fi

if in_part run; then
  tool eval out/p3/eval
  # the hook of check-secret.sh needs a shared libc
  tool eval out/p3/eval-glibc --target linux-x64-glibc
  tool machine out/p6/machine
  run eval-comptime sh compiler/eval/scripts/check-comptime.sh
  run eval-laws sh compiler/eval/scripts/check-laws.sh
  run eval-programs sh compiler/eval/scripts/check-programs.sh
  run eval-secret sh compiler/eval/scripts/check-secret.sh
  run eval-hash sh compiler/eval/scripts/check-hash.sh
  run growth sh compiler/machine/scripts/check-growth.sh
  run build-growth sh compiler/build/scripts/check-growth.sh
  run slices sh compiler/machine/scripts/check-slices.sh
  run memory sh compiler/machine/scripts/check-memory.sh
fi

if in_part tool; then
  run usage bash cli/scripts/check-usage.sh
  run eval bash cli/scripts/check-eval.sh
  run examples bash cli/scripts/check-examples.sh
  run modes bash cli/scripts/check-modes.sh
  run debug bash cli/scripts/check-debug.sh
  run doc sh cli/scripts/check-doc.sh
  run lsp sh cli/scripts/check-lsp.sh
  run options bash compiler/build/scripts/check-options.sh
  run threads bash compiler/build/scripts/check-threads.sh
  run files bash compiler/build/scripts/check-files.sh
  run encode-x64 bash compiler/x64/scripts/check-encode.sh
  run encode-arm64 bash compiler/arm64/scripts/check-encode.sh
  # programs for Windows, not run: the file, and how
  # Windows finds the caller at each instruction. All
  # share the routines of the runtime, so a few do
  tool machine out/p6/machine
  for t in windows-x64 windows-arm64; do
    run $t env TARGET=$t bash \
      compiler/machine/scripts/check-windows.sh handlers \
      clause_results left_cleanup_asks resume_left \
      tasks_clock callback_inside
  done
fi
[ -e "$log/failed" ] && bad=1
exit $bad
